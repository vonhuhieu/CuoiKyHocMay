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
  edible: 'bg-emerald-100 text-emerald-800 ring-emerald-300',
  poisonous: 'bg-rose-100 text-rose-800 ring-rose-300',
  inedible: 'bg-amber-100 text-amber-800 ring-amber-300',
}

const DEFAULT_LABEL = {
  edible: 'Ăn được',
  poisonous: 'Độc',
  inedible: 'Không ăn được',
}
</script>

<template>
  <span
    class="inline-flex items-center rounded-full font-semibold ring-1 ring-inset"
    :class="[
      STYLE_MAP[edibility] || 'bg-slate-100 text-slate-700 ring-slate-300',
      size === 'md' ? 'px-3 py-1 text-xs' : 'px-2.5 py-0.5 text-[11px]',
    ]"
  >
    {{ label || DEFAULT_LABEL[edibility] || edibility }}
  </span>
</template>
