<script setup>
import { computed } from 'vue'

const props = defineProps({
  models: {
    type: Array,
    default: () => [],
  },
})

const bestTestModel = computed(() => {
  if (!props.models.length) return null
  return [...props.models].sort((a, b) => b.test_top1_single - a.test_top1_single)[0]
})

const lightestModel = computed(() => {
  if (!props.models.length) return null
  return [...props.models].sort((a, b) => a.params_m - b.params_m)[0]
})
</script>

<template>
  <div class="space-y-6">
    <!-- Highlight Cards -->
    <section class="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <div class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-xs font-semibold uppercase text-slate-500">Bộ dữ liệu kiểm thử chung</p>
        <p class="mt-1 text-2xl font-bold text-slate-900">27 loài · 1.260 ảnh Test</p>
        <p class="mt-1 text-xs text-slate-500">Tổng 8.254 ảnh (5.770 Train / 1.224 Valid / 1.260 Test)</p>
      </div>
      <div v-if="bestTestModel" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-xs font-semibold uppercase text-slate-500">Test Top-1 cao nhất</p>
        <p class="mt-1 text-2xl font-bold text-blue-600">{{ bestTestModel.test_top1_single.toFixed(2) }}%</p>
        <p class="mt-1 text-xs text-slate-600">{{ bestTestModel.name }} ({{ bestTestModel.author }})</p>
      </div>
      <div v-if="lightestModel" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-xs font-semibold uppercase text-slate-500">Mô hình gọn nhẹ nhất</p>
        <p class="mt-1 text-2xl font-bold text-emerald-600">{{ lightestModel.params_m }}M tham số</p>
        <p class="mt-1 text-xs text-slate-600">
          {{ lightestModel.name }} ({{ lightestModel.checkpoint_mb }} MB)
        </p>
      </div>
    </section>

    <!-- Visual Bar Comparison -->
    <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <h2 class="mb-4 text-sm font-bold uppercase tracking-wide text-slate-700">
        Biểu đồ so sánh Test Top-1 Accuracy (Single vs TTA)
      </h2>
      <div class="space-y-4">
        <div v-for="m in models" :key="m.id" class="space-y-1.5">
          <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span class="font-bold text-slate-800">{{ m.name }} <span class="font-normal text-slate-500">({{ m.author }})</span></span>
            <span class="font-mono font-semibold text-slate-700">
              Single: {{ m.test_top1_single.toFixed(2) }}% · TTA: {{ m.test_top1_tta.toFixed(2) }}%
            </span>
          </div>
          <div class="relative h-3 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              class="h-full rounded-full transition-all"
              :style="{ width: `${m.test_top1_single}%`, backgroundColor: m.color }"
            />
            <div
              class="absolute top-0 bottom-0 w-0.5 bg-slate-800/50"
              style="left: 90%"
              title="Mốc yêu cầu 90%"
            />
          </div>
        </div>
      </div>
      <p class="mt-3 text-[11px] text-slate-400">
        * Đường gạch dọc tại 90% đánh dấu ngưỡng yêu cầu tối thiểu của đề tài. Tất cả 4 mô hình đều tự cài đặt từ đầu và huấn luyện Train from Scratch (không pretrained).
      </p>
    </section>

    <!-- Detailed Benchmark Table -->
    <section class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
      <div class="border-b border-slate-200 px-5 py-3.5">
        <h2 class="text-sm font-bold uppercase tracking-wide text-slate-700">
          Bảng tổng hợp chi tiết 4 mô hình trên tập Test (1.260 ảnh)
        </h2>
      </div>
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead class="bg-slate-50 text-xs uppercase text-slate-500">
            <tr>
              <th class="px-5 py-3 font-semibold">Mô hình</th>
              <th class="px-4 py-3 font-semibold">Thành viên</th>
              <th class="px-4 py-3 font-semibold">Trạng thái</th>
              <th class="px-4 py-3 text-right font-semibold">Tham số</th>
              <th class="px-4 py-3 text-right font-semibold">best.pt</th>
              <th class="px-4 py-3 font-semibold">Tiền xử lý</th>
              <th class="px-4 py-3 text-right font-semibold">Val Top-1</th>
              <th class="px-4 py-3 text-right font-semibold">Test Single</th>
              <th class="px-4 py-3 text-right font-semibold">Test TTA</th>
              <th class="px-4 py-3 text-right font-semibold">Top-5</th>
              <th class="px-4 py-3 text-right font-semibold">Macro F1</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 bg-white">
            <tr v-for="m in models" :key="m.id" class="hover:bg-slate-50/80">
              <td class="whitespace-nowrap px-5 py-3 font-semibold text-slate-900">
                <span class="mr-2 inline-block h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: m.color }" />
                {{ m.name }}
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-slate-600">{{ m.author }}</td>
              <td class="whitespace-nowrap px-4 py-3">
                <span
                  class="inline-flex rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
                  :class="m.loaded ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'"
                >
                  {{ m.loaded ? 'Đã nạp' : 'Lỗi nạp' }}
                </span>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono">{{ m.params_m }}M</td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono">{{ m.checkpoint_mb }} MB</td>
              <td class="whitespace-nowrap px-4 py-3 text-xs text-slate-600">{{ m.preprocess }}</td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono">{{ m.val_top1.toFixed(2) }}%</td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono font-bold text-slate-900">
                {{ m.test_top1_single.toFixed(2) }}%
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono font-semibold text-emerald-700">
                {{ m.test_top1_tta.toFixed(2) }}%
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono">{{ m.test_top5.toFixed(2) }}%</td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-mono">{{ m.macro_f1.toFixed(2) }}%</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>
