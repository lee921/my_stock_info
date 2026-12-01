<template>
  <div class="grid" style="gap: 14px">
    <!-- KPI 行 -->
    <div class="grid grid-kpi">
      <KpiCard
        label="行业板块主力净流入"
        :value="formatMoney(industrySum, { signed: true })"
        :sub="industryCount ? `${industryCount} 个行业板块` : '--'"
        :trend="industrySum"
        :series="industrySpark"
        icon="🏭"
        accent="accent-up"
      />
      <KpiCard
        label="概念板块主力净流入"
        :value="formatMoney(conceptSum, { signed: true })"
        :sub="conceptCount ? `${conceptCount} 个概念板块` : '--'"
        :trend="conceptSum"
        :series="conceptSpark"
        icon="💡"
        accent="accent-purple"
      />
      <KpiCard
        label="净流入板块数"
        :value="`${inflowCount} / ${totalCount}`"
        :sub="`净流出 ${outflowCount} 个`"
        icon="📈"
      />
      <KpiCard
        label="数据状态"
        :value="freshness.is_stale ? '数据滞后' : '已更新'"
        :sub="freshness.message || '尚无采集记录'"
        icon="⏱"
        :accent="freshness.is_stale ? 'accent-down' : ''"
      />
    </div>

    <!-- 行业 / 概念 TOP -->
    <div class="grid grid-2">
      <PanelCard title="行业板块资金流入 TOP20" icon="🏭">
        <template #actions>
          <RouterLink class="link-more" to="/rankings">更多 ›</RouterLink>
        </template>
        <RankingTable :rows="industryTop" @select="goSector" />
      </PanelCard>
      <PanelCard title="概念板块资金流入 TOP20" icon="💡">
        <template #actions>
          <RouterLink class="link-more" to="/rankings">更多 ›</RouterLink>
        </template>
        <RankingTable :rows="conceptTop" name-label="概念名称" @select="goSector" />
      </PanelCard>
    </div>

    <!-- 分布 + 流出 TOP -->
    <div class="grid grid-2-1">
      <PanelCard title="板块资金分布" icon="🍩">
        <div v-if="!totalCount" class="empty">暂无资金数据，等待采集任务运行</div>
        <DonutChart
          v-else
          :items="distributionItems"
          center-label="净流入合计"
          :center-value="formatMoney(industrySum + conceptSum, { signed: true })"
        />
      </PanelCard>
      <PanelCard title="主力资金净流出 TOP" icon="📉">
        <RankingTable :rows="outflowTop" :empty-text="error || '暂无数据'" @select="goSector" />
      </PanelCard>
    </div>

    <div v-if="error" class="notice">接口异常：{{ error }}</div>
    <div v-if="freshness.latest_job" class="notice">
      数据所属交易日：{{ tradeDateText }}；
      最近采集任务：{{ freshness.latest_job }}（{{ freshness.latest_job_status }}，
      {{ formatDateTime(freshness.latest_job_finished_at) }}）。
      <template v-if="freshness.latest_trade_date && String(freshness.latest_trade_date).includes('00:00:00')">
        日频数据没有盘中时分，交易日显示为当日。
      </template>
    </div>
    <div class="notice">
      资金分类为数据供应商依据成交特征统计的结果，不等同于真实机构资金流向；
      行业与概念板块成分股存在重叠，各板块净流入不可简单相加。数据仅供参考，不构成投资建议。
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import KpiCard from '../components/cards/KpiCard.vue'
import PanelCard from '../components/cards/PanelCard.vue'
import RankingTable from '../components/tables/RankingTable.vue'
import DonutChart from '../components/charts/DonutChart.vue'
import { formatMoney, formatDateTime } from '../composables/useFormat'
import { usePolling } from '../composables/usePolling'
import { rankInflow, rankOutflow } from '../api/rankings'
import { getFreshness } from '../api/system'

const router = useRouter()

const industryIn = ref([])
const conceptIn = ref([])
const outflow = ref([])
const freshness = ref({})

const { error } = usePolling(async () => {
  const [ind, con, out, fresh] = await Promise.all([
    rankInflow({ sector_type: 'industry', limit: 20 }),
    rankInflow({ sector_type: 'concept', limit: 20 }),
    rankOutflow({ limit: 20 }),
    getFreshness()
  ])
  industryIn.value = ind.items || []
  conceptIn.value = con.items || []
  outflow.value = out.items || []
  freshness.value = fresh || {}
})

const industryTop = computed(() => industryIn.value)
const conceptTop = computed(() => conceptIn.value)
const outflowTop = computed(() => outflow.value)

// 净流入合计（仅用于概览展示，不宣称是全市场口径）
const sum = (rows) => rows.reduce((acc, r) => acc + (r.main_net_inflow || 0), 0)
const industrySum = computed(() => sum(industryIn.value))
const conceptSum = computed(() => sum(conceptIn.value))
const industryCount = computed(() => industryIn.value.length)
const conceptCount = computed(() => conceptIn.value.length)
const industrySpark = computed(() => industryIn.value.slice(0, 12).map((r) => r.main_net_inflow || 0))
const conceptSpark = computed(() => conceptIn.value.slice(0, 12).map((r) => r.main_net_inflow || 0))

const totalCount = computed(() => industryIn.value.length + conceptIn.value.length)
const inflowCount = computed(
  () => [...industryIn.value, ...conceptIn.value].filter((r) => (r.main_net_inflow || 0) > 0).length
)
const outflowCount = computed(() => totalCount.value - inflowCount.value)

// 数据所属交易日（日频数据时分恒为 00:00，单独展示避免误解）
const tradeDateText = computed(() => {
  const d = freshness.value.latest_trade_date
  return d ? String(d).slice(0, 10) : '--'
})

const distributionItems = computed(() => {
  const items = []
  const indPos = industryIn.value.filter((r) => (r.main_net_inflow || 0) > 0).reduce((a, r) => a + r.main_net_inflow, 0)
  const conPos = conceptIn.value.filter((r) => (r.main_net_inflow || 0) > 0).reduce((a, r) => a + r.main_net_inflow, 0)
  if (indPos > 0) items.push({ name: '行业板块流入', value: indPos, color: '#3b82f6' })
  if (conPos > 0) items.push({ name: '概念板块流入', value: conPos, color: '#8b5cf6' })
  if (!items.length) {
    items.push({ name: '净流出', value: Math.abs(industrySum.value + conceptSum.value) || 1, color: '#22c55e' })
  }
  return items
})

function goSector(row) {
  router.push(`/sectors/${row.sector_code}`)
}
</script>
