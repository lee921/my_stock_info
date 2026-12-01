<template>
  <div class="stock-table">
    <div class="stock-toolbar">
      <input v-model="keyword" class="input" placeholder="搜索股票代码 / 名称" />
      <span class="stock-count">共 {{ filtered.length }} 只</span>
    </div>
    <div class="stock-scroll">
      <table class="table">
        <thead>
          <tr>
            <th class="left">股票代码</th>
            <th class="left">股票名称</th>
            <th>市场</th>
            <th>纳入关系日期</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!filtered.length">
            <td colspan="4"><div class="empty">暂无成分股</div></td>
          </tr>
          <tr v-for="s in visible" :key="s.stock_code + s.market" @click="$emit('select', s)">
            <td class="left">{{ s.stock_code }}</td>
            <td class="left"><span class="sector-name">{{ s.stock_name }}</span></td>
            <td><span class="tag" :class="s.market === 'SH' ? 'industry' : 'concept'">{{ s.market }}</span></td>
            <td>{{ formatDateTime(s.valid_from) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="filtered.length > pageSize" class="stock-more">
      <button class="btn" @click="pageSize += 50">加载更多</button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { formatDateTime } from '../../composables/useFormat'

const props = defineProps({ stocks: { type: Array, default: () => [] } })
defineEmits(['select'])

const keyword = ref('')
const pageSize = ref(50)

watch(() => props.stocks, () => { pageSize.value = 50 })

const filtered = computed(() => {
  const k = keyword.value.trim()
  if (!k) return props.stocks
  return props.stocks.filter(
    (s) => s.stock_code.includes(k) || (s.stock_name || '').includes(k)
  )
})
const visible = computed(() => filtered.value.slice(0, pageSize.value))
</script>

<style scoped>
.stock-toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }
.stock-toolbar .input { flex: 1; max-width: 260px; }
.stock-count { color: var(--text-3); font-size: 12px; }
.stock-scroll { max-height: 420px; overflow-y: auto; }
.stock-scroll::-webkit-scrollbar { width: 6px; }
.stock-scroll::-webkit-scrollbar-thumb { background: #24334f; border-radius: 3px; }
.stock-more { text-align: center; margin-top: 12px; }
</style>
