<template>
  <div class="grid" style="gap: 14px">
    <!-- 选择板块 -->
    <PanelCard title="选择板块" icon="🧭">
      <template #actions>
        <input v-model="keyword" class="input" placeholder="搜索板块名称 / 代码" />
      </template>
      <div class="sector-chips">
        <button
          v-for="s in filteredSectors"
          :key="s.sector_code"
          class="chip"
          :class="{ active: s.sector_code === code }"
          @click="selectSector(s.sector_code)"
        >
          {{ s.sector_name }}
          <span class="tag" :class="s.sector_type">{{ s.sector_type === 'industry' ? '行业' : '概念' }}</span>
        </button>
        <div v-if="!filteredSectors.length" class="empty">没有匹配的板块</div>
      </div>
    </PanelCard>

    <template v-if="code">
      <!-- 板块概览 -->
      <div class="grid grid-kpi">
        <KpiCard label="板块涨跌幅" :value="formatPct(quote.change_pct)" :trend="quote.change_pct" :sub="detail.sector_name" icon="📈" />
        <KpiCard label="主力净流入" :value="formatMoney(flow.main_net_inflow, { signed: true })" :trend="flow.main_net_inflow" icon="💰" accent="accent-up" />
        <KpiCard label="流入占比" :value="formatPct(flow.main_net_ratio)" :trend="flow.main_net_ratio" icon="📊" />
        <KpiCard label="成交额" :value="formatMoney(quote.amount ?? flow.amount)" :sub="`成分股 ${formatCount(detail.constituent_count)} 只`" icon="💵" />
      </div>

      <!-- 分档资金 + 窗口 -->
      <div class="grid grid-2">
        <PanelCard title="资金分档" icon="🧮">
          <div v-if="!hasTiers" class="empty">
            当日实时接口未返回超大/大/中/小单分档，仅提供主力净流入合计。
          </div>
          <table v-else class="table">
            <tbody>
              <tr v-for="row in tiers" :key="row.label">
                <td class="left">{{ row.label }}</td>
                <td :class="trendClass(row.value)" style="width: 46%">{{ formatMoney(row.value, { signed: true }) }}</td>
                <td style="width: 34%">
                  <div class="bar-wrap"><div class="bar" :style="barStyle(row.value)"></div></div>
                </td>
              </tr>
            </tbody>
          </table>
        </PanelCard>
        <PanelCard title="多时间窗口资金增量" icon="⏳">
          <div v-if="flow.series_granularity === 'daily'" class="notice" style="margin-bottom: 10px">
            当前仅有<b>日频</b>资金历史（间隔为交易日），无法计算 5/15/30 分钟窗口增量。
            分钟级数据需交易时段内采集分钟接口。
          </div>
          <table class="table">
            <thead><tr><th class="left">窗口</th><th>资金增量</th><th>每分钟速度</th><th>状态</th></tr></thead>
            <tbody>
              <tr v-for="w in flow.windows || []" :key="w.minutes">
                <td class="left">{{ w.minutes }} 分钟</td>
                <td :class="trendClass(w.delta)">{{ w.delta === null ? '数据不足' : formatMoney(w.delta, { signed: true }) }}</td>
                <td :class="trendClass(w.speed_per_min)">{{ w.speed_per_min === null ? '--' : formatMoney(w.speed_per_min, { signed: true }) + '/分' }}</td>
                <td :class="trendClass(w.delta)">{{ w.delta === null ? '—' : (w.positive ? '流入' : '流出') }}</td>
              </tr>
            </tbody>
          </table>
          <div class="notice" style="margin-top: 10px">
            窗口增量 = 当前累计净流入 − 窗口前累计净流入（差值，非累加）。历史覆盖不足时显示「数据不足」。
          </div>
        </PanelCard>
      </div>

      <!-- 资金趋势（多周期） -->
      <PanelCard title="板块资金趋势" icon="📉">
        <template #actions>
          <div class="seg">
            <button
              v-for="g in granularities"
              :key="g.key"
              :class="{ active: granularity === g.key }"
              @click="switchGranularity(g.key)"
            >{{ g.label }}</button>
          </div>
        </template>
        <div v-if="trendUnavailable" class="notice">{{ trendMessage }}</div>
        <template v-else>
          <div class="trend-meta" v-if="trendMeta">
            <span class="trend-meta-item" v-if="trendMeta.tradeDate">
              {{ trendMeta.tradeDate.includes('~') ? '区间' : '交易日' }} {{ trendMeta.tradeDate }}
            </span>
            <span class="trend-meta-sep" v-if="trendMeta.tradeDate">·</span>
            <span class="trend-meta-item" v-if="trendMeta.count">{{ trendMeta.count }} 个数据点</span>
            <span class="trend-meta-sep">·</span>
            <span class="trend-meta-item">{{ granularityLabel }}</span>
          </div>
          <LineTrend
            v-if="trendSeries.length && trendSeries[0].points.length"
            :series="trendSeries"
            :y-formatter="(v) => formatAxisMoney(v)"
          />
          <div v-else class="empty">该周期暂无数据</div>
        </template>
      </PanelCard>

      <!-- 成分股 -->
      <PanelCard title="板块成分股" icon="🧾">
        <template #actions><span class="link-more">{{ stocks.length }} 只</span></template>
        <StockTable :stocks="stocks" @select="openStock" />
      </PanelCard>
    </template>
    <div v-else class="notice">请选择一个板块查看详情。</div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PanelCard from '../components/cards/PanelCard.vue'
import KpiCard from '../components/cards/KpiCard.vue'
import StockTable from '../components/tables/StockTable.vue'
import LineTrend from '../components/charts/LineTrend.vue'
import { formatCount, formatMoney, formatPct, trendClass } from '../composables/useFormat'
import { listSectors, getSector, getSectorStocks, getSectorQuote } from '../api/sectors'
import { getIntradayAvailability, getSectorFlowHistory, getSectorMoneyFlow, getSectorTrend } from '../api/moneyFlow'
import { getStock } from '../api/stocks'

const route = useRoute()
const router = useRouter()

const code = ref(route.params.code || '')
const sectors = ref([])
const keyword = ref('')
const detail = ref({})
const quote = ref({})
const flow = ref({})
const stocks = ref([])
const history = ref([])
const historyMessage = ref('')

const filteredSectors = computed(() => {
  const k = keyword.value.trim()
  if (!k) return sectors.value.slice(0, 60)
  return sectors.value.filter((s) => s.sector_name.includes(k) || s.sector_code.includes(k)).slice(0, 60)
})

const hasTiers = computed(() => tiers.value.some((t) => t.value !== null && t.value !== undefined))

const tiers = computed(() => [
  { label: '超大单净额', value: flow.value.super_large_net },
  { label: '大单净额', value: flow.value.large_net },
  { label: '中单净额', value: flow.value.medium_net },
  { label: '小单净额', value: flow.value.small_net }
])

// ---- 多周期趋势 ----
const granularities = [
  { key: '1m', label: '分时' },
  { key: '5m', label: '5分钟' },
  { key: '15m', label: '15分钟' },
  { key: '30m', label: '30分钟' },
  { key: 'daily', label: '日频' }
]
const granularity = ref('daily')
const trendPoints = ref([])
const trendAvailable = ref(true)
const trendMessage = ref('')
const intraday = ref({ available: false })

const granularityLabel = computed(
  () => granularities.find((g) => g.key === granularity.value)?.label || ''
)
const trendUnavailable = computed(() => !trendAvailable.value)

const trendMeta = computed(() => {
  const pts = trendPoints.value
  if (!pts.length) return null
  const first = String(pts[0].time).slice(0, 10)
  const last = String(pts[pts.length - 1].time).slice(0, 10)
  const isDaily = granularity.value === 'daily'
  return {
    // 日频显示区间，避免只显示首个交易日造成误读
    tradeDate: isDaily && first !== last ? `${first} ~ ${last}` : last,
    count: pts.length
  }
})

const trendSeries = computed(() => {
  const pts = trendPoints.value
  if (!pts.length) return []
  const isDaily = granularity.value === 'daily'
  const pad = (n) => String(n).padStart(2, '0')
  const label = (iso) => {
    const d = new Date(iso)
    if (isDaily) return `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
    return `${pad(d.getHours())}:${pad(d.getMinutes())}`
  }
  const points = pts.map((p) => [
    label(p.time),
    isDaily ? p.main_net_inflow : p.amount
  ])
  return [
    {
      name: isDaily ? '主力净流入' : '成交额',
      points,
      color: isDaily ? '#ef4444' : '#3b82f6',
      area: true
    }
  ]
})

async function loadTrend() {
  const data = await getSectorTrend(code.value, granularity.value)
  trendAvailable.value = data.available
  trendMessage.value = data.message || ''
  trendPoints.value = data.points || []
}

function switchGranularity(g) {
  granularity.value = g
  loadTrend()
}

// 坐标轴刻度：用更紧凑的表示，保证小量级也能区分
function formatAxisMoney(v) {
  const abs = Math.abs(v)
  if (abs >= 1e8) return `${(v / 1e8).toFixed(1)}亿`
  if (abs >= 1e4) return `${(v / 1e4).toFixed(0)}万`
  return String(Math.round(v))
}

const maxTier = computed(() => Math.max(...tiers.value.map((t) => Math.abs(t.value || 0)), 1))
function barStyle(value) {
  const pct = (Math.abs(value || 0) / maxTier.value) * 100
  return { width: `${pct}%`, background: (value || 0) >= 0 ? 'var(--up)' : 'var(--down)' }
}

async function loadSectors() {
  const data = await listSectors({})
  sectors.value = data.items || []
  if (!code.value && sectors.value.length) {
    selectSector(sectors.value[0].sector_code)
  }
}

async function loadDetail() {
  if (!code.value) return
  const [d, q, f, s, h] = await Promise.allSettled([
    getSector(code.value),
    getSectorQuote(code.value),
    getSectorMoneyFlow(code.value),
    getSectorStocks(code.value),
    getSectorFlowHistory(code.value, { limit: 500 })
  ])
  detail.value = d.status === 'fulfilled' ? d.value : {}
  quote.value = q.status === 'fulfilled' ? q.value : {}
  flow.value = f.status === 'fulfilled' ? f.value : {}
  stocks.value = s.status === 'fulfilled' ? s.value.stocks || [] : []
  const hh = h.status === 'fulfilled' ? h.value : { points: [] }
  history.value = hh.points || []
  historyMessage.value = history.value.length ? '' : '暂无历史资金序列（分钟级接口受限或尚未采集）'
  await loadTrend()
}

function selectSector(c) {
  code.value = c
  router.push(`/sectors/${c}`)
  loadDetail()
}

function openStock(stock) {
  getStock(stock.stock_code, { market: stock.market }).then((data) => {
    router.push({ name: 'relation', query: { stock: data.stock_code, market: data.market } })
  })
}

watch(() => route.params.code, (c) => {
  if (c && c !== code.value) { code.value = c; loadDetail() }
})

async function init() {
  try {
    intraday.value = await getIntradayAvailability()
  } catch {
    intraday.value = { available: false }
  }
  await loadSectors()
  await loadDetail()
}

init()
</script>

<style scoped>
.sector-chips { display: flex; flex-wrap: wrap; gap: 8px; max-height: 150px; overflow-y: auto; }
.chip {
  display: inline-flex; align-items: center; gap: 6px;
  background: rgba(10, 16, 32, .6); border: 1px solid var(--border);
  color: var(--text-2); border-radius: 16px; padding: 6px 12px; font-size: 12px; cursor: pointer;
  transition: all .16s ease;
}
.chip:hover { border-color: var(--blue); color: var(--text-1); }
.chip.active { background: rgba(59, 130, 246, .18); border-color: var(--blue); color: #fff; }
.trend-meta {
  display: flex; align-items: center; flex-wrap: wrap; gap: 6px;
  margin-bottom: 6px; font-size: 12px; color: var(--text-3);
}
.trend-meta-item { white-space: nowrap; }
.trend-meta-sep { color: var(--border); }
.bar-wrap { height: 8px; background: rgba(148, 163, 184, .12); border-radius: 4px; overflow: hidden; }
.bar { height: 100%; border-radius: 4px; transition: width .3s ease; }
</style>
