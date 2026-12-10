<script setup>
defineProps({
  edibility: {
    type: String,
    required: true,
  },
  label: {
    type: String,
    default: '',
  },
  size: {
    type: String,
    default: 'sm',
  },
})

const STYLE_MAP = {
  edible: 'bg-emerald-50 text-emerald-800 ring-emerald-300',
  poisonous: 'bg-rose-50 text-rose-800 ring-rose-300',
  inedible: 'bg-slate-100 text-slate-700 ring-slate-300',
  uncertain: 'bg-orange-50 text-orange-800 ring-orange-300',
}

const DOT_MAP = {
  edible: 'bg-emerald-500',
  poisonous: 'bg-rose-500',
  inedible: 'bg-slate-400',
  uncertain: 'bg-orange-500',
}

const DEFAULT_LABEL = {
  edible: 'Ăn được',
  poisonous: 'Độc',
  inedible: 'Không ăn được',
  uncertain: 'Không chắc chắn / Cần kiểm tra lại',
}
</script>

<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-full font-semibold ring-1 ring-inset"
    :class="[
      STYLE_MAP[edibility] || 'bg-slate-100 text-slate-700 ring-slate-300',
      size === 'md' ? 'px-3 py-1 text-xs' : 'px-2.5 py-0.5 text-[11px]',
    ]"
  >
    <span class="h-1.5 w-1.5 shrink-0 rounded-full" :class="DOT_MAP[edibility] || 'bg-slate-400'" />
    <span>{{ label || DEFAULT_LABEL[edibility] || edibility }}</span>
  </span>
</template>
