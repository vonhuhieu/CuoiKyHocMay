<script setup>
defineProps({
  rank: {
    type: Number,
    required: true,
  },
  species: {
    type: String,
    required: true,
  },
  edibility: {
    type: String,
    required: true,
  },
  probability: {
    type: Number,
    required: true,
  },
  accentColor: {
    type: String,
    default: '#2563eb',
  },
})
</script>

<template>
  <div class="space-y-1">
    <div class="flex items-center justify-between gap-2 text-xs">
      <div class="flex min-w-0 items-center gap-1.5">
        <span class="w-4 shrink-0 text-[11px] font-semibold text-slate-400">#{{ rank }}</span>
        <span class="truncate font-medium text-slate-700" :title="species">{{ species }}</span>
        <span
          class="h-2 w-2 shrink-0 rounded-full"
          :class="{
            'bg-emerald-500': edibility === 'edible',
            'bg-rose-500': edibility === 'poisonous',
            'bg-amber-500': edibility === 'inedible',
          }"
          :title="edibility"
        />
      </div>
      <span class="shrink-0 font-mono text-xs font-semibold text-slate-700">
        {{ probability.toFixed(2) }}%
      </span>
    </div>
    <div class="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
      <div
        class="h-full rounded-full transition-all duration-300"
        :style="{ width: `${Math.min(100, Math.max(1, probability))}%`, backgroundColor: accentColor }"
      />
    </div>
  </div>
</template>
