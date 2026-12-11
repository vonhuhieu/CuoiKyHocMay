<script setup>
import { ref, computed, onMounted } from 'vue'
import AppHeader from '@/components/dungchung/AppHeader.vue'
import PredictView from '@/components/views/PredictView.vue'
import BenchmarkView from '@/components/views/BenchmarkView.vue'
import { fetchModels } from '@/services/api'

const activeTab = ref('predict')
const models = ref([])
const bootError = ref('')

const loadedCount = computed(() => models.value.filter((m) => m.loaded).length)

onMounted(async () => {
  try {
    models.value = await fetchModels()
  } catch (err) {
    bootError.value =
      err.message ||
      'Không kết nối được tới Backend FastAPI (http://127.0.0.1:8000). Vui lòng khởi chạy Backend trước.'
  }
})
</script>

<template>
  <div class="min-h-screen bg-slate-50">
    <AppHeader
      v-model:active-tab="activeTab"
      :loaded-count="loadedCount"
      :total-count="models.length || 4"
    />

    <main class="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div
        v-if="bootError"
        class="mb-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-800"
      >
        {{ bootError }}
      </div>

      <PredictView v-show="activeTab === 'predict'" :active="activeTab === 'predict'" />
      <BenchmarkView v-show="activeTab === 'benchmark'" :models="models" />
    </main>
  </div>
</template>
