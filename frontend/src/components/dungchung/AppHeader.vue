<script setup>
defineProps({
  activeTab: {
    type: String,
    required: true,
  },
  loadedCount: {
    type: Number,
    default: 0,
  },
  totalCount: {
    type: Number,
    default: 4,
  },
})

const emit = defineEmits(['update:activeTab'])
</script>

<template>
  <header class="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
      <div class="flex items-center gap-3">
        <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 text-lg font-bold text-white shadow-sm">
          M27
        </div>
        <div>
          <h1 class="text-base font-bold tracking-tight text-slate-900 sm:text-lg">
            Hệ thống Nhận diện 27 Loài Nấm
          </h1>
          <p class="text-xs text-slate-500">
            So sánh đồng thời 4 mô hình Deep Learning (Train from Scratch)
          </p>
        </div>
      </div>

      <div class="flex items-center gap-3">
        <nav class="flex rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            class="rounded-lg px-3.5 py-1.5 text-sm font-medium transition"
            :class="
              activeTab === 'predict'
                ? 'bg-white text-emerald-700 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            "
            @click="emit('update:activeTab', 'predict')"
          >
            Dự đoán & So sánh
          </button>
          <button
            type="button"
            class="rounded-lg px-3.5 py-1.5 text-sm font-medium transition"
            :class="
              activeTab === 'benchmark'
                ? 'bg-white text-emerald-700 shadow-xs'
                : 'text-slate-600 hover:text-slate-900'
            "
            @click="emit('update:activeTab', 'benchmark')"
          >
            Tổng quan Benchmark
          </button>
        </nav>

        <span
          class="hidden items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold sm:inline-flex"
          :class="
            loadedCount === totalCount && totalCount > 0
              ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
              : 'bg-amber-50 text-amber-700 ring-1 ring-amber-200'
          "
        >
          <span
            class="h-2 w-2 rounded-full"
            :class="loadedCount === totalCount && totalCount > 0 ? 'bg-emerald-500' : 'bg-amber-500'"
          />
          {{ loadedCount }}/{{ totalCount }} mô hình sẵn sàng
        </span>
      </div>
    </div>
  </header>
</template>
