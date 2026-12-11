<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import EdibilityBadge from '@/components/dungchung/EdibilityBadge.vue'
import ProbabilityBar from '@/components/dungchung/ProbabilityBar.vue'
import SafetyBanner from '@/components/dungchung/SafetyBanner.vue'
import { fetchSamples, predictSample, predictUpload } from '@/services/api'

const props = defineProps({
  active: {
    type: Boolean,
    default: true,
  },
})

const selectedFile = ref(null)
const selectedSampleId = ref(null)
const previewUrl = ref('')
const useTta = ref(false)
const loading = ref(false)
const errorMsg = ref('')
const isDragging = ref(false)
const prediction = ref(null)
const samples = ref([])
const fileInputRef = ref(null)

const cardGridClass = computed(() => {
  const n = prediction.value?.results?.length || 0
  if (n <= 1) return 'grid-cols-1 max-w-xl'
  if (n === 2) return 'grid-cols-1 md:grid-cols-2'
  if (n === 3) return 'grid-cols-1 md:grid-cols-2 xl:grid-cols-3'
  return 'grid-cols-1 md:grid-cols-2 xl:grid-cols-4'
})

function revokePreviewIfBlob() {
  if (previewUrl.value && previewUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(previewUrl.value)
  }
}

function handleFileSelect(file) {
  if (!file) return
  selectedSampleId.value = null
  selectedFile.value = file
  revokePreviewIfBlob()
  previewUrl.value = URL.createObjectURL(file)
  errorMsg.value = ''
  runPrediction()
}

function onSelectSample(sample) {
  selectedFile.value = null
  selectedSampleId.value = sample.id
  revokePreviewIfBlob()
  previewUrl.value = sample.image_url
  errorMsg.value = ''
  runPrediction()
}

function onFileChange(event) {
  const file = event.target.files?.[0]
  if (file) handleFileSelect(file)
  if (event.target) event.target.value = ''
}

function onDrop(event) {
  isDragging.value = false
  const file = event.dataTransfer?.files?.[0]
  if (file) handleFileSelect(file)
}

function buildPastedFile(blob, fallbackName = 'clipboard-image') {
  const mime = blob.type || 'image/png'
  const ext = (mime.split('/')[1] || 'png').replace('jpeg', 'jpg')
  const name = blob.name && blob.name !== 'image.png' ? blob.name : `${fallbackName}.${ext}`
  return new File([blob], name, { type: mime })
}

function onWindowPaste(event) {
  if (!props.active) return
  const clipboard = event.clipboardData
  if (!clipboard) return

  let imageFile = null
  const items = Array.from(clipboard.items || [])
  const imageItem = items.find((item) => item.kind === 'file' && item.type.startsWith('image/'))
  if (imageItem) {
    const rawFile = imageItem.getAsFile()
    if (rawFile) imageFile = buildPastedFile(rawFile, 'pasted-mushroom')
  }

  if (!imageFile) {
    const files = Array.from(clipboard.files || [])
    const fallbackFile = files.find((f) => f.type.startsWith('image/'))
    if (fallbackFile) imageFile = buildPastedFile(fallbackFile, 'pasted-mushroom')
  }

  if (imageFile) {
    event.preventDefault()
    handleFileSelect(imageFile)
  } else if (items.length > 0) {
    errorMsg.value = 'Clipboard hiện không chứa hình ảnh. Vui lòng sao chép ảnh nấm (hoặc chụp màn hình) rồi nhấn Ctrl+V.'
  }
}

async function onPasteFromClipboardButton() {
  errorMsg.value = ''
  if (!navigator.clipboard || typeof navigator.clipboard.read !== 'function') {
    errorMsg.value = 'Trình duyệt không hỗ trợ đọc Clipboard bằng nút bấm. Vui lòng nhấn trực tiếp phím Ctrl+V.'
    return
  }

  try {
    const clipboardItems = await navigator.clipboard.read()
    for (const item of clipboardItems) {
      const imageType = item.types.find((t) => t.startsWith('image/'))
      if (imageType) {
        const blob = await item.getType(imageType)
        handleFileSelect(buildPastedFile(blob, 'pasted-mushroom'))
        return
      }
    }
    errorMsg.value = 'Không tìm thấy hình ảnh trong Clipboard. Vui lòng sao chép một ảnh nấm trước khi dán.'
  } catch (err) {
    if (err?.name === 'NotAllowedError') {
      errorMsg.value = 'Trình duyệt chưa cấp quyền đọc Clipboard cho nút bấm. Vui lòng nhấn trực tiếp phím Ctrl+V.'
    } else {
      errorMsg.value = 'Không thể đọc ảnh từ Clipboard. Vui lòng thử nhấn trực tiếp phím Ctrl+V.'
    }
  }
}

onMounted(async () => {
  window.addEventListener('paste', onWindowPaste)
  try {
    samples.value = await fetchSamples()
  } catch {
    samples.value = []
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('paste', onWindowPaste)
  revokePreviewIfBlob()
})

async function runPrediction() {
  if (!selectedFile.value && !selectedSampleId.value) return
  loading.value = true
  errorMsg.value = ''
  try {
    if (selectedSampleId.value) {
      prediction.value = await predictSample(selectedSampleId.value, { tta: useTta.value, topK: 5 })
    } else {
      prediction.value = await predictUpload(selectedFile.value, { tta: useTta.value, topK: 5 })
    }
  } catch (err) {
    errorMsg.value = err.message || 'Không thể dự đoán ảnh. Vui lòng kiểm tra Backend đã chạy chưa.'
  } finally {
    loading.value = false
  }
}

function onToggleTta() {
  useTta.value = !useTta.value
  if (selectedFile.value || selectedSampleId.value) {
    runPrediction()
  }
}

function onClearImage() {
  selectedFile.value = null
  selectedSampleId.value = null
  prediction.value = null
  errorMsg.value = ''
  revokePreviewIfBlob()
  previewUrl.value = ''
}
</script>

<template>
  <div class="space-y-6">
    <SafetyBanner
      :poisonous-alert="Boolean(prediction?.consensus?.any_poisonous_warning)"
      :cross-risk-warnings="prediction?.consensus?.cross_risk_warnings || []"
      :low-confidence-edible="Boolean(prediction?.consensus?.low_confidence_edible)"
    />

    <!-- Hero 2-column Workspace: Left = Input + Samples, Right = Verdict & Safety -->
    <section class="grid grid-cols-1 gap-5 lg:grid-cols-12">
      <!-- Left: Image Input + 8 Quick Test Samples -->
      <div class="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-xs font-bold uppercase tracking-wider text-slate-700">
            1. Ảnh nấm đầu vào
          </h2>
          <div class="flex items-center gap-2">
            <button
              v-if="previewUrl"
              type="button"
              class="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 transition hover:bg-slate-100"
              @click="onClearImage"
            >
              Xóa
            </button>
            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold transition"
              :class="
                useTta
                  ? 'border-emerald-500 bg-emerald-50 text-emerald-700'
                  : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
              "
              @click="onToggleTta"
            >
              <span class="h-1.5 w-1.5 rounded-full" :class="useTta ? 'bg-emerald-500' : 'bg-slate-400'" />
              TTA: {{ useTta ? 'BẬT' : 'TẮT' }}
            </button>
          </div>
        </div>

        <!-- Compact Image Stage / Dropzone -->
        <div
          class="relative flex h-60 cursor-pointer flex-col items-center justify-center overflow-hidden rounded-xl border-2 transition"
          :class="
            previewUrl
              ? 'border-slate-200 bg-slate-900'
              : isDragging
                ? 'border-dashed border-emerald-500 bg-emerald-50/70'
                : 'border-dashed border-slate-300 bg-slate-50/70 hover:border-emerald-400 hover:bg-emerald-50/30'
          "
          @click="fileInputRef?.click()"
          @dragover.prevent="isDragging = true"
          @dragleave.prevent="isDragging = false"
          @drop.prevent="onDrop"
        >
          <input
            ref="fileInputRef"
            type="file"
            accept="image/jpeg,image/png,image/webp,image/bmp"
            class="hidden"
            @change="onFileChange"
          />

          <template v-if="previewUrl">
            <img
              :src="previewUrl"
              alt="Ảnh nấm đầu vào"
              class="h-full w-full object-contain"
            />
            <div class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-slate-950/80 via-slate-950/30 to-transparent px-3 py-2 text-center text-[11px] text-slate-200">
              Nhấn để đổi ảnh hoặc <kbd class="rounded bg-white/20 px-1 py-0.5 font-mono text-[10px]">Ctrl+V</kbd> dán ảnh mới
            </div>
          </template>
          <template v-else>
            <div class="mb-2.5 flex h-11 w-11 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
              <svg class="h-5 w-5" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
              </svg>
            </div>
            <p class="px-4 text-center text-sm font-semibold text-slate-700">
              Kéo thả, nhấn chọn hoặc dán ảnh (<kbd class="rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">Ctrl+V</kbd>)
            </p>
            <p class="mt-1 text-[11px] text-slate-500">JPG, PNG, WEBP · Tối đa 15 MB</p>
          </template>
        </div>

        <!-- Action Buttons -->
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-2">
            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs font-semibold text-emerald-800 transition hover:bg-emerald-100"
              @click="onPasteFromClipboardButton"
            >
              Dán Clipboard
              <kbd class="rounded border border-emerald-300 bg-white px-1 py-0.5 font-mono text-[10px] font-bold text-emerald-700">Ctrl+V</kbd>
            </button>
            <button
              type="button"
              class="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
              @click="fileInputRef?.click()"
            >
              Chọn tệp...
            </button>
          </div>
          <span v-if="prediction" class="truncate text-[11px] text-slate-500" :title="prediction.filename">
            {{ prediction.image_width }}×{{ prediction.image_height }}px
          </span>
        </div>

        <div
          v-if="errorMsg"
          class="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700"
        >
          {{ errorMsg }}
        </div>

        <!-- 8 Quick Demo Samples -->
        <div v-if="samples.length" class="border-t border-slate-100 pt-3">
          <p class="mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Hoặc chọn nhanh {{ samples.length }} ảnh mẫu từ tập Test
          </p>
          <div class="grid grid-cols-4 gap-2">
            <button
              v-for="s in samples"
              :key="s.id"
              type="button"
              class="group relative overflow-hidden rounded-lg border text-left transition"
              :class="
                selectedSampleId === s.id
                  ? 'border-emerald-500 ring-2 ring-emerald-200'
                  : 'border-slate-200 hover:border-emerald-300'
              "
              :title="`${s.species} (${s.edibility_vi})`"
              @click="onSelectSample(s)"
            >
              <img :src="s.image_url" :alt="s.species" class="h-14 w-full object-cover transition group-hover:scale-105" />
              <div class="flex items-center gap-1 bg-white px-1.5 py-1">
                <span
                  class="h-1.5 w-1.5 shrink-0 rounded-full"
                  :class="{
                    'bg-emerald-500': s.edibility === 'edible',
                    'bg-rose-500': s.edibility === 'poisonous',
                    'bg-slate-400': s.edibility === 'inedible',
                  }"
                />
                <span class="truncate text-[10px] font-medium text-slate-700">{{ s.species.split(' ')[0] }}</span>
              </div>
            </button>
          </div>
        </div>
      </div>

      <!-- Right: Live Verdict / Consensus & Safety Rules -->
      <div class="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-7">
        <!-- Loading State -->
        <div
          v-if="loading"
          class="flex h-full min-h-64 flex-col items-center justify-center gap-3 text-center"
        >
          <span class="h-8 w-8 animate-spin rounded-full border-3 border-emerald-600 border-t-transparent" />
          <p class="text-sm font-semibold text-emerald-800">
            Đang chạy dự đoán song song trên các mô hình đã nạp...
          </p>
        </div>

        <!-- Consensus Result State -->
        <template v-else-if="prediction">
          <div class="space-y-4">
            <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
              <p class="text-xs font-bold uppercase tracking-wider text-emerald-700">
                Kết quả đồng thuận ({{ prediction.consensus.vote_count }}/{{ prediction.consensus.total_models }} mô hình đồng nhất)
              </p>
              <span class="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-slate-600">
                {{ prediction.tta ? '2-View TTA' : 'Single-view' }}
              </span>
            </div>

            <div>
              <div class="flex flex-wrap items-center gap-2.5">
                <h3 class="text-2xl font-bold tracking-tight text-slate-900">
                  {{ prediction.consensus.agreed_species }}
                </h3>
                <EdibilityBadge
                  :edibility="prediction.consensus.display_edibility"
                  :label="prediction.consensus.display_edibility_vi"
                  size="md"
                />
              </div>
              <p class="mt-1 text-sm text-slate-500">
                Tên thường gọi: <strong class="font-medium text-slate-700">{{ prediction.consensus.common_name }}</strong>
              </p>
            </div>

            <!-- Safety Rule 1: Low-confidence Edible Gate -->
            <div
              v-if="prediction.consensus.low_confidence_edible"
              class="rounded-xl border border-orange-200 bg-orange-50 px-3.5 py-2.5 text-xs text-orange-900"
            >
              <p class="font-bold">Ngưỡng an toàn thực phẩm (&lt; 75%):</p>
              <p class="mt-0.5 leading-relaxed">
                Loài dự đoán có đặc tính gốc là <em>Ăn được</em>, nhưng xác suất trung bình chỉ đạt
                <strong>{{ prediction.consensus.avg_confidence.toFixed(2) }}%</strong> (&lt; 75%). Hệ thống chuyển sang trạng thái
                <strong>Không chắc chắn / Cần kiểm tra lại</strong> để tránh rủi ro nhận diện nhầm nấm độc.
              </p>
            </div>

            <!-- Safety Rule 2: Top-3 Cross-Risk Poisonous Override -->
            <div
              v-if="prediction.consensus.cross_risk_warnings?.length"
              class="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-900"
            >
              <p class="font-bold text-rose-800">Cảnh báo rủi ro chéo (Safety Override — Top-3):</p>
              <ul class="mt-1 space-y-1">
                <li v-for="w in prediction.consensus.cross_risk_warnings" :key="w.species">
                  • Cảnh báo: Có đặc trưng gần giống loài độc
                  <strong>{{ w.species }}</strong> ({{ w.common_name }}) —
                  <strong class="font-mono">{{ w.probability.toFixed(2) }}%</strong> (Top-{{ w.rank }}).
                </li>
              </ul>
            </div>

            <!-- 3 Summary KPI Tiles -->
            <div class="grid grid-cols-3 gap-3 pt-1">
              <div class="rounded-xl border border-slate-100 bg-slate-50/80 p-3 text-center">
                <p class="text-[11px] font-medium text-slate-500">Độ tin cậy TB</p>
                <p class="mt-1 font-mono text-lg font-bold text-slate-900">
                  {{ prediction.consensus.avg_confidence.toFixed(2) }}%
                </p>
              </div>
              <div class="rounded-xl border border-slate-100 bg-slate-50/80 p-3 text-center">
                <p class="text-[11px] font-medium text-slate-500">Nhanh nhất</p>
                <p class="mt-1 truncate text-xs font-bold text-emerald-700" :title="prediction.consensus.fastest_model">
                  {{ prediction.consensus.fastest_model }}
                </p>
                <p class="font-mono text-[11px] text-slate-500">{{ prediction.consensus.fastest_latency_ms }} ms</p>
              </div>
              <div class="rounded-xl border border-slate-100 bg-slate-50/80 p-3 text-center">
                <p class="text-[11px] font-medium text-slate-500">Tổng thời gian</p>
                <p class="mt-1 font-mono text-lg font-bold text-slate-900">
                  {{ prediction.total_latency_ms }} ms
                </p>
              </div>
            </div>

            <!-- Per-Model Quick Confidence Comparison Strip -->
            <div class="rounded-xl border border-slate-100 bg-slate-50/60 p-3.5">
              <p class="mb-2.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
                So sánh nhanh độ tự tin &amp; tốc độ từng mô hình
              </p>
              <div class="space-y-2">
                <div v-for="r in prediction.results" :key="r.model_id" class="space-y-1">
                  <div class="flex items-center justify-between gap-2 text-xs">
                    <span class="truncate font-semibold text-slate-700">
                      <span class="mr-1.5 inline-block h-2 w-2 rounded-full" :style="{ backgroundColor: r.color }" />
                      {{ r.model_name }}
                      <span class="font-normal text-slate-400">→ {{ r.top1.scientific_name }}</span>
                    </span>
                    <span class="shrink-0 font-mono text-[11px] font-bold text-slate-700">
                      {{ r.top1.probability.toFixed(1) }}% · {{ r.latency_ms }}ms
                    </span>
                  </div>
                  <div class="h-1.5 w-full overflow-hidden rounded-full bg-slate-200/80">
                    <div
                      class="h-full rounded-full transition-all"
                      :style="{ width: `${Math.min(100, Math.max(2, r.top1.probability))}%`, backgroundColor: r.color }"
                    />
                  </div>
                </div>
              </div>
            </div>
          </div>

          <p class="mt-4 border-t border-slate-100 pt-3 text-[11px] text-slate-400">
            Ảnh hiện tại: <strong class="text-slate-600">{{ prediction.filename }}</strong> · Xem chi tiết Top-5 từng mô hình ở bên dưới.
          </p>
        </template>

        <!-- Clean Empty Guided State -->
        <div v-else class="flex h-full flex-col justify-center gap-5 py-4">
          <div>
            <span class="inline-flex rounded-full bg-emerald-50 px-3 py-1 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200">
              Sẵn sàng nhận diện 27 loài nấm
            </span>
            <h3 class="mt-3 text-xl font-bold tracking-tight text-slate-900">
              Tải ảnh, dán Ctrl+V hoặc bấm chọn 1 ảnh mẫu bên trái
            </h3>
            <p class="mt-1.5 text-xs leading-relaxed text-slate-500">
              Hệ thống chạy song song các mô hình Deep Learning huấn luyện từ đầu (Train from Scratch) và tự động áp dụng 2 lớp bảo vệ an toàn thực phẩm:
            </p>
          </div>

          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div class="rounded-xl border border-orange-200/80 bg-orange-50/60 p-4">
              <p class="text-xs font-bold text-orange-900">1. Ngưỡng tin cậy Ăn được (≥ 75%)</p>
              <p class="mt-1.5 text-[11px] leading-relaxed text-orange-800/90">
                Khi Top-1 &lt; 75%, không gắn nhãn "Ăn được" mà chuyển sang <strong>Không chắc chắn / Cần kiểm tra lại</strong>.
              </p>
            </div>
            <div class="rounded-xl border border-rose-200/80 bg-rose-50/60 p-4">
              <p class="text-xs font-bold text-rose-900">2. Cảnh báo rủi ro chéo (Top-3 &gt; 15%)</p>
              <p class="mt-1.5 text-[11px] leading-relaxed text-rose-800/90">
                Nếu Top-3 có loài <strong>Độc</strong> với xác suất &gt; 15%, bật cảnh báo đặc trưng gần giống loài độc đó.
              </p>
            </div>
          </div>

          <div class="rounded-xl border border-slate-100 bg-slate-50/70 px-4 py-3 text-[11px] text-slate-500">
            <strong class="text-slate-700">Mẹo thuyết trình:</strong> Bấm chọn trực tiếp 8 ảnh mẫu (gồm nấm Độc, Ăn được, Không ăn được) ở cột trái và bật/tắt <strong>TTA</strong> để so sánh tốc độ &amp; độ tự tin ngay lập tức.
          </div>
        </div>
      </div>
    </section>

    <!-- Parallel Model Cards & Comparison Table -->
    <template v-if="prediction && !loading">
      <section>
        <h2 class="mb-3 text-xs font-bold uppercase tracking-wider text-slate-700">
          2. Chi tiết dự đoán song song ({{ prediction.results.length }} mô hình · Top-5 Softmax)
        </h2>
        <div class="grid gap-4" :class="cardGridClass">
          <article
            v-for="item in prediction.results"
            :key="item.model_id"
            class="flex flex-col rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition hover:shadow-md"
          >
            <div class="mb-3 flex items-start justify-between gap-2 border-b border-slate-100 pb-3">
              <div class="min-w-0">
                <div class="flex items-center gap-2">
                  <span class="h-2.5 w-2.5 shrink-0 rounded-full" :style="{ backgroundColor: item.color }" />
                  <h3 class="text-sm font-bold leading-snug text-slate-900">
                    {{ item.model_name }}
                  </h3>
                </div>
                <p class="mt-0.5 text-[11px] text-slate-500">
                  Họ {{ item.family }} · {{ item.author }} · {{ item.params_m }}M params
                </p>
              </div>
              <span class="shrink-0 rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                {{ item.latency_ms }} ms
              </span>
            </div>

            <!-- Top-1 Highlight -->
            <div class="mb-3 rounded-xl bg-slate-50 p-3">
              <div class="flex flex-wrap items-center justify-between gap-1.5">
                <span class="text-[10px] font-bold uppercase tracking-wide text-slate-400">Dự đoán Top-1</span>
                <EdibilityBadge :edibility="item.display_edibility" :label="item.display_edibility_vi" />
              </div>
              <p class="mt-1.5 text-sm font-bold text-slate-900">
                {{ item.top1.scientific_name }}
              </p>
              <div class="mt-1 flex items-center justify-between text-xs">
                <span class="truncate text-slate-500">{{ item.top1.common_name }}</span>
                <span class="font-mono font-bold" :style="{ color: item.color }">
                  {{ item.top1.probability.toFixed(2) }}%
                </span>
              </div>
            </div>

            <!-- Per-Model Safety Override Warnings -->
            <div
              v-if="item.cross_risk_warnings?.length"
              class="mb-3 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-2 text-[11px] leading-snug text-rose-800"
            >
              <p v-for="w in item.cross_risk_warnings" :key="w.species" class="font-medium">
                ⚠ Cảnh báo: Có đặc trưng gần giống loài độc <strong>{{ w.species }}</strong> ({{ w.probability.toFixed(2) }}%).
              </p>
            </div>
            <div
              v-else-if="item.low_confidence_edible"
              class="mb-3 rounded-lg border border-orange-200 bg-orange-50 px-2.5 py-2 text-[11px] leading-snug text-orange-800"
            >
              ⚠ Xác suất Top-1 &lt; 75%: Không xác nhận "Ăn được", cần kiểm tra thêm.
            </div>

            <!-- Top-5 Bars -->
            <div class="mt-auto space-y-2.5">
              <ProbabilityBar
                v-for="cand in item.top_k"
                :key="cand.rank"
                :rank="cand.rank"
                :species="cand.scientific_name"
                :edibility="cand.edibility"
                :probability="cand.probability"
                :accent-color="item.color"
              />
            </div>

            <div class="mt-3 border-t border-slate-100 pt-2 text-[11px] text-slate-400">
              {{ item.preprocess }} · ΣSoftmax = {{ item.softmax_sum.toFixed(4) }}
            </div>
          </article>
        </div>
      </section>

      <!-- Direct Comparison Table -->
      <section class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
        <div class="border-b border-slate-200 px-5 py-3.5">
          <h2 class="text-xs font-bold uppercase tracking-wider text-slate-700">
            3. Bảng so sánh kết quả trên ảnh hiện tại
          </h2>
        </div>
        <div class="overflow-x-auto">
          <table class="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead class="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th class="px-5 py-3 font-semibold">Mô hình</th>
                <th class="px-4 py-3 font-semibold">Thành viên</th>
                <th class="px-4 py-3 font-semibold">Loài dự đoán (Top-1)</th>
                <th class="px-4 py-3 font-semibold">Trạng thái an toàn</th>
                <th class="px-4 py-3 text-right font-semibold">Độ tự tin</th>
                <th class="px-4 py-3 text-right font-semibold">Thời gian</th>
                <th class="px-4 py-3 text-right font-semibold">Tham số</th>
                <th class="px-4 py-3 text-right font-semibold">Test Acc</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 bg-white">
              <tr v-for="row in prediction.results" :key="row.model_id" class="hover:bg-slate-50/80">
                <td class="whitespace-nowrap px-5 py-3 font-semibold text-slate-900">
                  <span class="mr-2 inline-block h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: row.color }" />
                  {{ row.model_name }}
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-slate-600">{{ row.author }}</td>
                <td class="whitespace-nowrap px-4 py-3 font-medium text-slate-800">
                  {{ row.top1.scientific_name }}
                </td>
                <td class="whitespace-nowrap px-4 py-3">
                  <EdibilityBadge :edibility="row.display_edibility" :label="row.display_edibility_vi" />
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-mono font-bold text-slate-900">
                  {{ row.top1.probability.toFixed(2) }}%
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-mono text-slate-700">
                  {{ row.latency_ms }} ms
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-mono text-slate-600">
                  {{ row.params_m }}M
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-right font-mono font-semibold text-emerald-700">
                  {{ row.test_top1_single.toFixed(2) }}%
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>
