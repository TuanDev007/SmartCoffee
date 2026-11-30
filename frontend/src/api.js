// Hàm gọi API dùng chung. credentials: "include" để trình duyệt gửi kèm
// cookie phiên đăng nhập trong mỗi request.
export async function goiApi(duongDan, options = {}) {
  const res = await fetch(duongDan, {
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  let data = null;
  try {
    data = await res.json();
  } catch {
    // một số API (vd đăng xuất) có thể không trả JSON
  }

  if (!res.ok) {
    const thongBaoLoi = data?.detail || `Lỗi ${res.status}`;
    throw new Error(thongBaoLoi);
  }
  return data;
}
