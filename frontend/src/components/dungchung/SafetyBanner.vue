<script setup>
defineProps({
  poisonousAlert: {
    type: Boolean,
    default: false,
  },
})
</script>

<template>
  <div
    class="rounded-xl border px-4 py-3 text-xs leading-relaxed"
    :class="
      poisonousAlert
        ? 'border-rose-300 bg-rose-50 text-rose-900'
        : 'border-amber-200 bg-amber-50/80 text-amber-900'
    "
  >
    <p v-if="poisonousAlert" class="font-bold text-rose-800">
      CẢNH BÁO AN TOÀN: Có ít nhất 1 mô hình dự đoán đây là LOÀI NẤM ĐỘC!
    </p>
    <p>
      <strong>Lưu ý học thuật:</strong> Kết quả phân loại chỉ phục vụ mục đích nghiên cứu và thử nghiệm môn Học máy &amp; Ứng dụng.
      Tuyệt đối <strong>không</strong> sử dụng kết quả từ mô hình AI để quyết định ăn nấm ngoài thực tế.
    </p>
  </div>
</template>
