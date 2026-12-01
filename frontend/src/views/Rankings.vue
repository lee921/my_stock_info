<template>
  <div class="grid" style="gap: 14px">
    <PanelCard title="板块资金排名" icon="📊">
      <template #actions>
        <div class="seg">
          <button :class="{ active: sectorType === 'industry' }" @click="switchType('industry')">行业</button>
          <button :class="{ active: sectorType === 'concept' }" @click="switchType('concept')">概念</button>
          <button :class="{ active: sectorType === '' }" @click="switchType('')">全部</button>
        </div>
        <div class="seg">
          <button v-for="t in tabs" :key="t.key" :class="{ active: kind === t.key }" @click="switchKind(t.key)">
            {{ t.label }}
          </button>
        </div>
      </template>

      <div v-if="kind === 'acceleration'">
        <AccelerationTable :rows="rows" :empty-text="message || '暂无数据'" @select="goSector" />
        <div v-if="message" class="notice" style="margin-top: 12px">{{ message }}</div>
      </div>
      <RankingTable
        v-else
        :rows="rows"
        :name-label="sectorType === 'concept' ? '概念名称' : '板块名称'"
        :empty-text="message || '暂无数据'"
        @select="goSector"
      />
      <div v-if="!rows.length && hint" class="notice" style="margin-top: 12px">{{ hint }}</div>
      <div v-if="error" class="notice" style="margin-top: 12px">接口异常：{{ error }}</div>
    </PanelCard>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import PanelCard from '../components/cards/PanelCard.vue'
import RankingTable from '../components/tables/RankingTable.vue'
import AccelerationTable from '../components/tables/AccelerationTable.vue'
import { usePolling } from '../composables/usePolling'
import {
  rankAcceleration, rankAmount, rankChange, rankInflow, rankOutflow, rankRatio
} from '../api/rankings'

const router = useRouter()
const sectorType = ref('industry')
const kind = ref('inflow')
const rows = ref([])
const message = ref('')
const hint = ref('')

const tabs = [
  { key: 'inflow', label: '净流入' },
  { key: 'outflow', label: '净流出' },
  { key: 'acceleration', label: '资金增速' },
  { key: 'change', label: '涨跌幅' },
  { key: 'ratio', label: '流入占比' },
  { key: 'amount', label: '成交额' }
]

const fetchers = {
  inflow: (p) => rankInflow({ ...p }),
  outflow: (p) => rankOutflow({ ...p }),
  acceleration: (p) => rankAcceleration({ ...p }),
  change: (p) => rankChange({ direction: 'up', ...p }),
  ratio: (p) => rankRatio({ ...p }),
  amount: (p) => rankAmount({ ...p })
}

const { error, refresh } = usePolling(async () => {
  const params = { limit: 50 }
  if (sectorType.value) params.sector_type = sectorType.value
  const data = await fetchers[kind.value](params)
  rows.value = data.items || []
  message.value = data.message || ''
  hint.value = explainEmpty()
})

// 成交额数据源限制说明：概念板块来自历史资金报表，行业板块无对应接口
function explainEmpty() {
  if (rows.value.length) return ''
  if (kind.value === 'amount' && sectorType.value === 'industry') {
    return '行业板块成交额数据源未提供：东方财富行业资金报表不含成交额字段，'
      + '历史资金报表仅覆盖概念板块。切换「概念」可查看成交额排名。'
  }
  return ''
}

function switchType(t) { sectorType.value = t; refresh() }
function switchKind(k) { kind.value = k; refresh() }
function goSector(row) { router.push(`/sectors/${row.sector_code}`) }
</script>
