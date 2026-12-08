<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import EdibilityBadge from '@/components/dungchung/EdibilityBadge.vue'
import ProbabilityBar from '@/components/dungchung/ProbabilityBar.vue'
import SafetyBanner from '@/components/dungchung/SafetyBanner.vue'
import { predictUpload } from '@/services/api'

const selectedFile = ref(null)
const previewUrl = ref('')
const useTta = ref(false)
const loading = ref(false)
const errorMsg = ref('')
const isDragging = ref(false)
const prediction = ref(null)
const fileInputRef = ref(null)

function handleFileSelect(file) {
  if (!file) return
  selectedFile.value = file
  if (previewUrl.value && previewUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(previewUrl.value)
  }
  previewUrl.value = URL.createObjectURL(file)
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
    errorMsg.value = 'Clipboard hiện không chứa hình ảnh. Hãy sao chép ảnh nấm (hoặc chụp màn hình) rồi nhấn Ctrl+V.'
  }
}

async function onPasteFromClipboardButton() {
  errorMsg.value = ''
  if (!navigator.clipboard || typeof navigator.clipboard.read !== 'function') {
    errorMsg.value = 'Trình duyệt không hỗ trợ đọc Clipboard bằng nút bấm. Con hãy nhấn trực tiếp phím Ctrl+V nhé.'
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
    errorMsg.value = 'Không tìm thấy hình ảnh trong Clipboard. Hãy sao chép một ảnh nấm trước khi dán.'
  } catch (err) {
    if (err?.name === 'NotAllowedError') {
      errorMsg.value = 'Trình duyệt chưa cấp quyền đọc Clipboard cho nút bấm. Con hãy nhấn trực tiếp phím Ctrl+V nhé.'
    } else {
      errorMsg.value = 'Không thể đọc ảnh từ Clipboard. Con hãy thử nhấn trực tiếp phím Ctrl+V.'
    }
  }
}

onMounted(() => {
  window.addEventListener('paste', onWindowPaste)
})

onBeforeUnmount(() => {
  window.removeEventListener('paste', onWindowPaste)
  if (previewUrl.value && previewUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(previewUrl.value)
  }
})

async function runPrediction() {
  if (!selectedFile.value) return
  loading.value = true
  errorMsg.value = ''
  try {
    prediction.value = await predictUpload(selectedFile.value, { tta: useTta.value, topK: 5 })
  } catch (err) {
    errorMsg.value = err.message || 'Không thể dự đoán ảnh. Hãy kiểm tra Backend đã chạy chưa.'
  } finally {
    loading.value = false
  }
}

function onToggleTta() {
  useTta.value = !useTta.value
  if (selectedFile.value) {
    runPrediction()
  }
}

function onClearImage() {
  selectedFile.value = null
  prediction.value = null
  errorMsg.value = ''
  if (previewUrl.value && previewUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(previewUrl.value)
  }
  previewUrl.value = ''
}
</script>

<template>
  <div class="space-y-6">
    <SafetyBanner :poisonous-alert="Boolean(prediction?.consensus?.any_poisonous_warning)" />

    <!-- Khu vuc tai / dan anh dau vao -->
    <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
      <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 class="text-sm font-bold uppercase tracking-wide text-slate-700">
          1. Tải hoặc dán ảnh nấm đầu vào
        </h2>
        <div class="flex items-center gap-2">
          <button
            v-if="previewUrl"
            type="button"
            class="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-600 transition hover:bg-slate-100"
            @click="onClearImage"
          >
            Xóa ảnh
          </button>
          <button
            type="button"
            class="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold transition"
            :class="
              useTta
                ? 'border-emerald-500 bg-emerald-50 text-emerald-700'
                : 'border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100'
            "
            @click="onToggleTta"
          >
            <span
              class="h-2 w-2 rounded-full"
              :class="useTta ? 'bg-emerald-500' : 'bg-slate-400'"
            />
            TTA (Lật ngang): {{ useTta ? 'BẬT' : 'TẮT' }}
          </button>
        </div>
      </div>

      <div
        class="relative flex min-h-56 cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-5 text-center transition"
        :class="
          isDragging
            ? 'border-emerald-500 bg-emerald-50/70'
            : 'border-slate-300 bg-slate-50/60 hover:border-emerald-400 hover:bg-emerald-50/30'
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
            class="max-h-64 rounded-lg object-contain shadow-sm"
          />
          <p class="mt-2.5 text-xs text-slate-500">
            Nhấn để đổi ảnh, kéo thả hoặc nhấn <kbd class="rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">Ctrl+V</kbd> để dán ảnh mới
          </p>
        </template>
        <template v-else>
          <div class="mb-2 flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
            <svg class="h-6 w-6" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
            </svg>
          </div>
          <p class="text-sm font-semibold text-slate-700">
            Kéo thả, nhấn để chọn hoặc dán ảnh (<kbd class="rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-xs font-semibold text-slate-700">Ctrl+V</kbd>)
          </p>
          <p class="mt-1 text-xs text-slate-500">Hỗ trợ JPG, PNG, WEBP (tối đa 15 MB) · Dự đoán đồng thời trên 4 mô hình</p>
        </template>
      </div>

      <div class="mt-3 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            class="inline-flex items-center justify-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-2 text-xs font-semibold text-emerald-800 transition hover:border-emerald-300 hover:bg-emerald-100/80"
            @click="onPasteFromClipboardButton"
          >
            <svg class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            Dán ảnh từ Clipboard
            <kbd class="rounded border border-emerald-300 bg-white px-1.5 py-0.5 font-mono text-[10px] font-bold text-emerald-700">Ctrl+V</kbd>
          </button>
          <button
            type="button"
            class="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
            @click="fileInputRef?.click()"
          >
            Chọn tệp từ máy...
          </button>
        </div>

        <span v-if="prediction" class="text-xs text-slate-500">
          File: <strong class="text-slate-700">{{ prediction.filename }}</strong>
          ({{ prediction.image_width }}×{{ prediction.image_height }}px)
        </span>
      </div>

      <div
        v-if="errorMsg"
        class="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700"
      >
        {{ errorMsg }}
      </div>
    </section>

    <!-- Loading indicator -->
    <div
      v-if="loading"
      class="flex items-center justify-center gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/70 py-8 text-sm font-semibold text-emerald-800"
    >
      <span class="h-5 w-5 animate-spin rounded-full border-2 border-emerald-600 border-t-transparent" />
      Đang chạy dự đoán đồng thời trên cả 4 mô hình (DenseNet-201, VGG19-BN, MobileNetV4-SE, Res2Net50-CBAM)...
    </div>

    <!-- Ket qua dong thuan + 4 the + bang so sanh -->
    <template v-if="prediction && !loading">
      <!-- Consensus Summary -->
      <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p class="text-xs font-bold uppercase tracking-wide text-emerald-700">
              Kết quả đồng thuận 4 mô hình ({{ prediction.consensus.vote_count }}/{{ prediction.consensus.total_models }} đồng nhất)
            </p>
            <div class="mt-1 flex flex-wrap items-center gap-3">
              <h3 class="text-xl font-bold text-slate-900">
                {{ prediction.consensus.agreed_species }}
              </h3>
              <span class="text-sm text-slate-500">({{ prediction.consensus.common_name }})</span>
              <EdibilityBadge
                :edibility="prediction.consensus.edibility"
                :label="prediction.consensus.edibility_vi"
                size="md"
              />
            </div>
          </div>

          <div class="grid grid-cols-3 gap-3 text-center">
            <div class="rounded-xl bg-slate-50 px-3.5 py-2">
              <p class="text-[11px] text-slate-500">Độ tin cậy TB</p>
              <p class="text-base font-bold text-slate-900">{{ prediction.consensus.avg_confidence.toFixed(2) }}%</p>
            </div>
            <div class="rounded-xl bg-slate-50 px-3.5 py-2">
              <p class="text-[11px] text-slate-500">Nhanh nhất</p>
              <p class="text-xs font-bold text-emerald-700">{{ prediction.consensus.fastest_model }}</p>
              <p class="text-[11px] text-slate-500">{{ prediction.consensus.fastest_latency_ms }} ms</p>
            </div>
            <div class="rounded-xl bg-slate-50 px-3.5 py-2">
              <p class="text-[11px] text-slate-500">Tổng thời gian</p>
              <p class="text-base font-bold text-slate-900">{{ prediction.total_latency_ms }} ms</p>
            </div>
          </div>
        </div>
      </section>

      <!-- 4 Model Cards -->
      <section>
        <h2 class="mb-3 text-sm font-bold uppercase tracking-wide text-slate-700">
          2. Chi tiết dự đoán song song từ 4 mô hình (Top-5 Softmax)
        </h2>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          <article
            v-for="item in prediction.results"
            :key="item.model_id"
            class="flex flex-col rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition hover:shadow-md"
          >
            <div class="mb-3 flex items-start justify-between gap-2 border-b border-slate-100 pb-3">
              <div class="min-w-0">
                <div class="flex items-center gap-2">
                  <span class="h-2.5 w-2.5 shrink-0 rounded-full" :style="{ backgroundColor: item.color }" />
                  <h3 class="truncate text-sm font-bold text-slate-900" :title="item.model_name">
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
            <div class="mb-4 rounded-xl bg-slate-50 p-3">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-semibold uppercase text-slate-400">Dự đoán Top-1</span>
                <EdibilityBadge :edibility="item.top1.edibility" :label="item.top1.edibility_vi" />
              </div>
              <p class="mt-1 truncate text-sm font-bold text-slate-900" :title="item.top1.scientific_name">
                {{ item.top1.scientific_name }}
              </p>
              <div class="mt-1 flex items-center justify-between text-xs">
                <span class="truncate text-slate-500">{{ item.top1.common_name }}</span>
                <span class="font-mono font-bold" :style="{ color: item.color }">
                  {{ item.top1.probability.toFixed(2) }}%
                </span>
              </div>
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
          <h2 class="text-sm font-bold uppercase tracking-wide text-slate-700">
            3. Bảng so sánh kết quả 4 mô hình trên ảnh hiện tại
          </h2>
        </div>
        <div class="overflow-x-auto">
          <table class="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead class="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th class="px-5 py-3 font-semibold">Mô hình</th>
                <th class="px-4 py-3 font-semibold">Thành viên</th>
                <th class="px-4 py-3 font-semibold">Loài dự đoán (Top-1)</th>
                <th class="px-4 py-3 font-semibold">Phân nhóm</th>
                <th class="px-4 py-3 text-right font-semibold">Độ tự tin</th>
                <th class="px-4 py-3 text-right font-semibold">Thời gian</th>
                <th class="px-4 py-3 text-right font-semibold">Tham số</th>
                <th class="px-4 py-3 text-right font-semibold">Test Acc (chuẩn)</th>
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
                  <EdibilityBadge :edibility="row.top1.edibility" :label="row.top1.edibility_vi" />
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
