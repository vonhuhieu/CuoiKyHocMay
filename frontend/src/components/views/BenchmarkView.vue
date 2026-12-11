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

const safestModel = computed(() => {
  const valid = props.models.filter((m) => typeof m.dangerous_errors === 'number')
  if (!valid.length) return null
  return [...valid].sort((a, b) => a.dangerous_errors - b.dangerous_errors)[0]
})

// Zoomed bar scale (80% -> 100%) so differences between 88.97% and 92.70% are clearly visible
function zoomedPct(val) {
  const clamped = Math.max(80, Math.min(100, Number(val) || 80))
  return ((clamped - 80) / 20) * 100
}

// SVG Scatter Plot coordinates: X = params_m (5..30M), Y = test_top1_tta (88..94%)
const scatterPoints = computed(() => {
  return props.models.map((m) => {
    const x = 46 + ((Math.min(30, Math.max(5, m.params_m)) - 5) / 25) * 320
    const y = 178 - ((Math.min(94, Math.max(88, m.test_top1_tta)) - 88) / 6) * 145
    const r = Math.max(7, Math.min(14, 5 + m.checkpoint_mb / 14))
    return { ...m, cx: x, cy: y, r }
  })
})

const y90Line = 178 - ((90 - 88) / 6) * 145
</script>

<template>
  <div class="space-y-6">
    <!-- 4 Highlight KPI Cards -->
    <section class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <div class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500">Bộ dữ liệu kiểm thử</p>
        <p class="mt-1.5 text-2xl font-bold text-slate-900">27 loài · 1.260 ảnh</p>
        <p class="mt-1 text-xs text-slate-500">Tổng 8.254 ảnh (5.770 / 1.224 / 1.260)</p>
      </div>
      <div v-if="bestTestModel" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500">Test Top-1 cao nhất</p>
        <p class="mt-1.5 text-2xl font-bold text-blue-600">{{ bestTestModel.test_top1_single.toFixed(2) }}%</p>
        <p class="mt-1 text-xs text-slate-600">{{ bestTestModel.name }} ({{ bestTestModel.author }})</p>
      </div>
      <div v-if="lightestModel" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500">Gọn nhẹ nhất</p>
        <p class="mt-1.5 text-2xl font-bold text-emerald-600">{{ lightestModel.params_m }}M tham số</p>
        <p class="mt-1 text-xs text-slate-600">{{ lightestModel.name }} ({{ lightestModel.checkpoint_mb }} MB)</p>
      </div>
      <div v-if="safestModel" class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500">Ít lỗi nguy hiểm nhất</p>
        <p class="mt-1.5 text-2xl font-bold text-orange-600">{{ safestModel.dangerous_errors }} / 1.260 ca</p>
        <p class="mt-1 text-xs text-slate-600">{{ safestModel.name }} ({{ safestModel.author }})</p>
      </div>
    </section>

    <!-- 2-Column Visual Analysis: Zoomed Accuracy Bars + Efficiency Scatter Plot -->
    <section class="grid grid-cols-1 gap-5 lg:grid-cols-12">
      <!-- Left: Zoomed Single vs TTA Comparison (80% -> 100%) -->
      <div class="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-7">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-xs font-bold uppercase tracking-wider text-slate-700">
              1. So sánh Test Top-1 Accuracy (Single vs TTA)
            </h2>
            <p class="mt-0.5 text-[11px] text-slate-400">
              Thang đo phóng đại 80% → 100% để quan sát rõ chênh lệch quanh mốc 90%
            </p>
          </div>
          <div class="flex items-center gap-3 text-[11px] text-slate-500">
            <span class="inline-flex items-center gap-1.5">
              <span class="h-2.5 w-2.5 rounded-xs bg-slate-700" /> Single
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="h-2.5 w-2.5 rounded-xs bg-slate-400" /> TTA (2-view)
            </span>
          </div>
        </div>

        <div class="space-y-4">
          <div v-for="m in models" :key="m.id" class="space-y-1.5">
            <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span class="font-bold text-slate-800">
                <span class="mr-1.5 inline-block h-2 w-2 rounded-full" :style="{ backgroundColor: m.color }" />
                {{ m.name }} <span class="font-normal text-slate-500">({{ m.author }})</span>
              </span>
              <span class="font-mono text-[11px] font-semibold text-slate-700">
                Single: {{ m.test_top1_single.toFixed(2) }}% ·
                <span class="text-emerald-700">TTA: {{ m.test_top1_tta.toFixed(2) }}%</span>
              </span>
            </div>

            <!-- Single bar -->
            <div class="relative h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                class="h-full rounded-full transition-all"
                :style="{ width: `${zoomedPct(m.test_top1_single)}%`, backgroundColor: m.color }"
              />
              <div
                class="absolute top-0 bottom-0 w-0.5 bg-rose-500/75"
                style="left: 50%"
                title="Mốc yêu cầu 90%"
              />
            </div>

            <!-- TTA bar -->
            <div class="relative h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                class="h-full rounded-full opacity-55 transition-all"
                :style="{ width: `${zoomedPct(m.test_top1_tta)}%`, backgroundColor: m.color }"
              />
              <div
                class="absolute top-0 bottom-0 w-0.5 bg-rose-500/75"
                style="left: 50%"
                title="Mốc yêu cầu 90%"
              />
            </div>
          </div>
        </div>

        <div class="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 font-mono text-[10px] text-slate-400">
          <span>80%</span>
          <span class="font-sans font-semibold text-rose-600">▲ Mốc yêu cầu 90%</span>
          <span>100%</span>
        </div>
      </div>

      <!-- Right: Efficiency vs Accuracy Trade-off Scatter Plot -->
      <div class="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-5">
        <div>
          <h2 class="text-xs font-bold uppercase tracking-wider text-slate-700">
            2. Đánh đổi Hiệu năng vs Độ gọn nhẹ
          </h2>
          <p class="mt-0.5 text-[11px] text-slate-400">
            Góc trên-trái = Chính xác cao &amp; Nhẹ tham số (kích thước chấm ~ dung lượng best.pt)
          </p>
        </div>

        <svg viewBox="0 0 400 215" class="mt-3 w-full overflow-visible">
          <!-- Grid lines -->
          <g stroke="#e2e8f0" stroke-width="1" stroke-dasharray="3 3">
            <line x1="46" y1="33" x2="380" y2="33" />
            <line x1="46" y1="81" x2="380" y2="81" />
            <line x1="46" :y1="y90Line" x2="380" :y2="y90Line" stroke="#f43f5e" stroke-opacity="0.55" />
            <line x1="46" y1="178" x2="380" y2="178" stroke="#cbd5e1" stroke-dasharray="0" />
            <line x1="46" y1="25" x2="46" y2="178" stroke="#cbd5e1" stroke-dasharray="0" />
          </g>

          <!-- Optimal zone highlight -->
          <rect x="47" y="26" width="135" :height="y90Line - 26" fill="#ecfdf5" opacity="0.65" rx="6" />
          <text x="54" y="40" font-size="9" fill="#047857" font-weight="600">Vùng tối ưu (Nhẹ &amp; &gt;90%)</text>

          <!-- Y-axis labels -->
          <g font-size="9.5" fill="#64748b" text-anchor="end">
            <text x="40" y="36">94%</text>
            <text x="40" y="84">92%</text>
            <text x="40" :y="y90Line + 3" fill="#e11d48" font-weight="700">90%</text>
            <text x="40" y="181">88%</text>
          </g>

          <!-- X-axis labels -->
          <g font-size="9.5" fill="#64748b" text-anchor="middle">
            <text x="46" y="194">5M</text>
            <text x="110" y="194">10M</text>
            <text x="174" y="194">15M</text>
            <text x="238" y="194">20M</text>
            <text x="302" y="194">25M</text>
            <text x="366" y="194">30M</text>
            <text x="213" y="210" font-weight="600" fill="#475569">Số lượng tham số (Triệu params)</text>
          </g>

          <!-- Data points -->
          <g v-for="pt in scatterPoints" :key="pt.id">
            <circle
              :cx="pt.cx"
              :cy="pt.cy"
              :r="pt.r"
              :fill="pt.color"
              fill-opacity="0.88"
              stroke="#ffffff"
              stroke-width="2"
            >
              <title>{{ pt.name }}: {{ pt.params_m }}M params, {{ pt.checkpoint_mb }} MB, TTA {{ pt.test_top1_tta }}%</title>
            </circle>
            <text
              :x="pt.cx"
              :y="pt.cy - pt.r - 4"
              font-size="9.5"
              font-weight="700"
              fill="#1e293b"
              text-anchor="middle"
            >
              {{ pt.family }} ({{ pt.test_top1_tta.toFixed(1) }}%)
            </text>
          </g>
        </svg>
      </div>
    </section>

    <!-- Practical Insights / Analysis Summary -->
    <section class="grid grid-cols-1 gap-4 md:grid-cols-3">
      <div class="rounded-2xl border border-emerald-200/80 bg-emerald-50/50 p-4">
        <p class="text-xs font-bold text-emerald-900">Tối ưu triển khai Web / Mobile</p>
        <p class="mt-1.5 text-xs leading-relaxed text-emerald-950/80">
          <strong>MobileNetV4-Conv-Medium-SE (Oanh)</strong> chỉ dùng <strong>10.08M tham số (38.9 MB)</strong> — nhẹ gấp 2×–2.6× so với VGG19/Res2Net, suy luận nhanh nhất trên CPU và đạt <strong>ít lỗi nguy hiểm nhất (17 ca)</strong>.
        </p>
      </div>
      <div class="rounded-2xl border border-blue-200/80 bg-blue-50/50 p-4">
        <p class="text-xs font-bold text-blue-900">Độ chính xác tổng thể cao nhất</p>
        <p class="mt-1.5 text-xs leading-relaxed text-blue-950/80">
          <strong>DenseNet-201 (Hiếu)</strong> dẫn đầu Test Top-1 (<strong>92.70%</strong>) và Macro F1 (<strong>92.69%</strong>), theo sát là <strong>VGG19-BN (Phi)</strong> với Top-5 đạt <strong>99.44%</strong> và TTA <strong>91.98%</strong>.
        </p>
      </div>
      <div class="rounded-2xl border border-orange-200/80 bg-orange-50/50 p-4">
        <p class="text-xs font-bold text-orange-900">Cơ chế an toàn thực phẩm đa lớp</p>
        <p class="mt-1.5 text-xs leading-relaxed text-orange-950/80">
          Website kết hợp <strong>Đồng thuận đa mô hình</strong> + <strong>Ngưỡng tin cậy Ăn được ≥ 75%</strong> + <strong>Cảnh báo rủi ro chéo Top-3 loài độc &gt; 15%</strong> nhằm giảm thiểu tối đa rủi ro nhầm nấm độc.
        </p>
      </div>
    </section>

    <!-- Detailed Benchmark Table -->
    <section class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
      <div class="border-b border-slate-200 px-5 py-3.5">
        <h2 class="text-xs font-bold uppercase tracking-wider text-slate-700">
          3. Bảng tổng hợp chi tiết 4 mô hình trên tập Test (1.260 ảnh)
        </h2>
      </div>
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead class="bg-slate-50 text-[11px] uppercase text-slate-500">
            <tr>
              <th class="whitespace-nowrap px-5 py-3 font-semibold">Mô hình</th>
              <th class="whitespace-nowrap px-3 py-3 font-semibold">Thành viên</th>
              <th class="whitespace-nowrap px-3 py-3 font-semibold">Trạng thái</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Tham số</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">best.pt</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Val Top-1</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Test Single</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Test TTA</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Top-5</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Macro F1</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">An toàn (Ăn/K)</th>
              <th class="whitespace-nowrap px-3 py-3 text-right font-semibold">Lỗi nguy hiểm</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 bg-white">
            <tr v-for="m in models" :key="m.id" class="hover:bg-slate-50/80">
              <td class="whitespace-nowrap px-5 py-3 font-semibold text-slate-900">
                <span class="mr-2 inline-block h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: m.color }" />
                {{ m.name }}
              </td>
              <td class="whitespace-nowrap px-3 py-3 text-slate-600">{{ m.author }}</td>
              <td class="whitespace-nowrap px-3 py-3">
                <span
                  class="inline-flex cursor-default rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
                  :class="m.loaded ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'"
                  :title="m.loaded ? `Đã nạp (${m.device})` : (m.error || 'Không tìm thấy checkpoint')"
                >
                  {{ m.loaded ? 'Đã nạp' : 'Lỗi nạp' }}
                </span>
              </td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono">{{ m.params_m }}M</td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono">{{ m.checkpoint_mb }} MB</td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono">{{ m.val_top1.toFixed(2) }}%</td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono font-bold text-slate-900">
                {{ m.test_top1_single.toFixed(2) }}%
              </td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono font-semibold text-emerald-700">
                {{ m.test_top1_tta.toFixed(2) }}%
              </td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono">{{ m.test_top5.toFixed(2) }}%</td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono">{{ m.macro_f1.toFixed(2) }}%</td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono text-slate-700">
                {{ m.edible_vs_not_acc != null ? `${m.edible_vs_not_acc.toFixed(2)}%` : '—' }}
              </td>
              <td class="whitespace-nowrap px-3 py-3 text-right font-mono font-semibold text-rose-700">
                {{ m.dangerous_errors != null ? m.dangerous_errors : '—' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>
