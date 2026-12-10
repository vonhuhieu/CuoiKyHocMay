<script setup>
defineProps({
  poisonousAlert: {
    type: Boolean,
    default: false,
  },
  crossRiskWarnings: {
    type: Array,
    default: () => [],
  },
  lowConfidenceEdible: {
    type: Boolean,
    default: false,
  },
})
</script>

<template>
  <div
    class="rounded-2xl border px-4 py-3 text-xs leading-relaxed shadow-xs transition-colors"
    :class="
      poisonousAlert
        ? 'border-rose-300 bg-rose-50/90 text-rose-900'
        : crossRiskWarnings.length || lowConfidenceEdible
          ? 'border-orange-300 bg-orange-50/90 text-orange-950'
          : 'border-slate-200 bg-white text-slate-600'
    "
  >
    <div v-if="poisonousAlert" class="mb-1 flex items-center gap-2 font-bold text-rose-800">
      <span class="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-rose-600 text-[11px] font-bold text-white">!</span>
      <span>CẢNH BÁO AN TOÀN: Có ít nhất 1 mô hình dự đoán đây là LOÀI NẤM ĐỘC!</span>
    </div>

    <div
      v-for="w in crossRiskWarnings"
      :key="w.species"
      class="mb-1 flex items-center gap-2 font-semibold text-orange-900"
    >
      <span class="inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-orange-500 text-[11px] font-bold text-white">!</span>
      <span>
        Cảnh báo rủi ro chéo (Safety Override): Có đặc trưng gần giống loài độc
        <strong class="underline decoration-orange-400">{{ w.species }}</strong>
        ({{ w.probability.toFixed(2) }}% · Top-{{ w.rank }}).
      </span>
    </div>

    <div v-if="lowConfidenceEdible && !poisonousAlert" class="mb-1 font-semibold text-orange-900">
      Chế độ an toàn thực phẩm: Xác suất Top-1 dưới 75% nên hệ thống không hiển thị nhãn "Ăn được" và chuyển sang "Không chắc chắn / Cần kiểm tra lại".
    </div>

    <p class="text-[11px] opacity-90">
      <strong>Lưu ý học thuật:</strong> Kết quả phân loại chỉ phục vụ nghiên cứu môn Học máy &amp; Ứng dụng.
      Tuyệt đối <strong>không</strong> dùng kết quả AI để quyết định ăn nấm ngoài thực tế.
    </p>
  </div>
</template>
