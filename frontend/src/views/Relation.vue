<template>
  <div class="grid" style="gap: 14px">
    <PanelCard title="股票所属板块" icon="🔗">
      <template #actions>
        <input v-model="stockCode" class="input" placeholder="输入股票代码，如 000001" @keyup.enter="lookup" />
        <select v-model="market" class="select">
          <option value="">自动</option>
          <option value="SH">沪市</option>
          <option value="SZ">深市</option>
          <option value="BJ">北交所</option>
        </select>
        <button class="btn" :disabled="!stockCode" @click="lookup">查询</button>
      </template>

      <div v-if="searchError" class="notice">查询失败：{{ searchError }}</div>
      <div v-if="stock.stock_code" class="stock-head">
        <div>
          <div class="stock-title">
            {{ stock.stock_name }}
            <span class="sector-code">{{ stock.stock_code }} · {{ stock.market }}</span>
            <span v-if="stock.is_st" class="tag" style="background: rgba(34,197,94,.16); color: #86efac">ST</span>
          </div>
          <div class="stock-sub">共属 {{ stock.sectors?.length || 0 }} 个板块</div>
        </div>
      </div>
      <div class="sector-links" v-if="stock.sectors && stock.sectors.length">
        <button
          v-for="s in stock.sectors"
          :key="s.sector_code"
          class="chip"
          @click="$router.push(`/sectors/${s.sector_code}`)"
        >
          {{ s.sector_name }}
          <span class="tag" :class="s.sector_type">{{ s.sector_type === 'industry' ? '行业' : '概念' }}</span>
        </button>
      </div>
      <div v-else-if="!stock.stock_code && !searchError" class="empty">
        输入股票代码查询其所属的行业与概念板块。<br />
        提示：板块成分股需先执行成分股同步脚本才会写入关系表。
      </div>
    </PanelCard>

    <PanelCard title="多板块共同成分股" icon="🧩">
      <template #actions>
        <input v-model="codesInput" class="input" style="min-width: 280px" placeholder="板块代码，逗号分隔，如 BK0830,BK0425" @keyup.enter="intersect" />
        <button class="btn" :disabled="parsedCodes.length < 2" @click="intersect">求交集</button>
      </template>
      <div v-if="interError" class="notice">查询失败：{{ interError }}</div>
      <div v-if="interResult && !interResult.stocks?.length" class="empty">
        这 {{ interResult.sector_codes.length }} 个板块没有共同成分股，或成分股尚未同步。
      </div>
      <table v-if="interResult && interResult.stocks && interResult.stocks.length" class="table">
        <thead><tr><th class="left">股票代码</th><th class="left">股票名称</th><th>市场</th></tr></thead>
        <tbody>
          <tr v-for="s in interResult.stocks.slice(0, 100)" :key="s.stock_code + s.market">
            <td class="left">{{ s.stock_code }}</td>
            <td class="left"><span class="sector-name">{{ s.stock_name }}</span></td>
            <td><span class="tag" :class="s.market === 'SH' ? 'industry' : 'concept'">{{ s.market }}</span></td>
          </tr>
        </tbody>
      </table>
      <div v-if="interResult && interResult.stocks && interResult.stocks.length" class="stock-sub" style="margin-top: 10px">
        共同成分股共 {{ interResult.total }} 只
      </div>
    </PanelCard>

    <PanelCard title="成分股关系状态" icon="📋">
      <table class="table">
        <thead><tr><th class="left">板块</th><th>当前成分股</th><th>关系起点</th></tr></thead>
        <tbody>
          <tr v-if="!syncedSectors.length"><td colspan="3"><div class="empty">{{ syncedEmpty }}</div></td></tr>
          <tr v-for="s in syncedSectors" :key="s.sector_code" @click="$router.push(`/sectors/${s.sector_code}`)">
            <td class="left">
              <span class="sector-name">{{ s.sector_name }}</span>
              <span class="sector-code">{{ s.sector_code }}</span>
            </td>
            <td>{{ s.constituent_count }}</td>
            <td>{{ formatDateTime(s.updated_at) }}</td>
          </tr>
        </tbody>
      </table>
      <div class="notice" style="margin-top: 12px">
        成分股关系按交易日快照维护：新增成分插入新关系，移除成分标记失效而不删除历史。
      </div>
    </PanelCard>

    <div class="notice">
      股票可同时属于多个行业与概念板块；概念板块之间成分股存在重叠。
      共同成分股用于观察板块关联，不代表资金归因结论。
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import PanelCard from '../components/cards/PanelCard.vue'
import { formatDateTime } from '../composables/useFormat'
import { getStock, getSharedConstituents } from '../api/stocks'
import { getSector, listSectors } from '../api/sectors'

const route = useRoute()
const stockCode = ref('')
const market = ref('')
const stock = ref({})
const searchError = ref('')

const codesInput = ref('')
const interResult = ref(null)
const interError = ref('')

const syncedSectors = ref([])
const syncedEmpty = ref('正在读取成分股关系…')

const parsedCodes = computed(() =>
  codesInput.value.split(',').map((c) => c.trim()).filter(Boolean)
)

async function lookup() {
  if (!stockCode.value) return
  searchError.value = ''
  try {
    stock.value = await getStock(stockCode.value.trim(), { market: market.value || undefined })
  } catch (e) {
    stock.value = {}
    searchError.value = e.message
  }
}

async function intersect() {
  interError.value = ''
  try {
    interResult.value = await getSharedConstituents(parsedCodes.value.join(','))
  } catch (e) {
    interResult.value = null
    interError.value = e.message
  }
}

// 展示已有成分股关系的板块，方便用户知道哪些板块已可下钻
async function loadSyncedSectors() {
  const { items } = await listSectors({})
  const details = await Promise.all(
    items.map((s) => getSector(s.sector_code).catch(() => null))
  )
  syncedSectors.value = details
    .filter((d) => d && d.constituent_count > 0)
    .sort((a, b) => b.constituent_count - a.constituent_count)
    .slice(0, 12)
  syncedEmpty.value = '尚未同步任何板块成分股；运行 python scripts/sync_constituents.py 后此处会显示。'
}

onMounted(() => {
  if (route.query.stock) {
    stockCode.value = String(route.query.stock)
    market.value = String(route.query.market || '')
    lookup()
  }
  loadSyncedSectors()
})
</script>

<style scoped>
.chip {
  display: inline-flex; align-items: center; gap: 6px;
  background: rgba(10, 16, 32, .6); border: 1px solid var(--border);
  color: var(--text-2); border-radius: 16px; padding: 6px 12px; font-size: 12px; cursor: pointer;
  transition: all .16s ease;
}
.chip:hover { border-color: var(--blue); color: var(--text-1); }
.stock-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.stock-title { font-size: 20px; font-weight: 700; }
.stock-sub { color: var(--text-3); font-size: 12px; margin-top: 4px; }
.sector-links { display: flex; flex-wrap: wrap; gap: 8px; }
</style>
