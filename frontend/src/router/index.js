import { createRouter, createWebHistory } from 'vue-router'
import Overview from '../views/Overview.vue'
import Rankings from '../views/Rankings.vue'
import SectorDetail from '../views/SectorDetail.vue'
import Relation from '../views/Relation.vue'

const routes = [
  { path: '/', redirect: '/overview' },
  { path: '/overview', name: 'overview', component: Overview, meta: { title: '市场总览' } },
  { path: '/rankings', name: 'rankings', component: Rankings, meta: { title: '板块排行' } },
  { path: '/sectors/:code?', name: 'sector', component: SectorDetail, meta: { title: '板块详情' } },
  { path: '/relation', name: 'relation', component: Relation, meta: { title: '关联分析' } }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
