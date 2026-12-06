// Moki hay viết **chữ đậm** kiểu Markdown: chỉ đổi phần đó thành <strong>, còn lại giữ nguyên chữ
export default function ChuMoki({ chu }) {
  return chu
    .split(/(\*\*[^*]+\*\*)/g)
    .map((doan, i) =>
      doan.startsWith("**") && doan.endsWith("**") ? (
        <strong key={i}>{doan.slice(2, -2)}</strong>
      ) : (
        doan
      ),
    );
}

// ---------- Workspace: chỉ vẽ component trong danh mục ----------
