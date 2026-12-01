// Icon vẽ bằng SVG ngay trong code, không cần cài thêm thư viện icon.
export default function Icon({ duongVe }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      style={{ flexShrink: 0 }}
    >
      {duongVe}
    </svg>
  );
}
