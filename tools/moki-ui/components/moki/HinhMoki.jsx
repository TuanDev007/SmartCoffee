import { useId } from "react";
import "./HinhMoki.css";

// Hình linh vật Moki (blob xanh, bản animation v0.2 người dùng gửi).
// Hình SVG chỉ viết một lần ở đây; chuyển động nằm trong HinhMoki.css.
// trangThai: "idle" (nghỉ) | "happy" (cười) | "thinking" (suy nghĩ) | "working" (làm việc)
//   -> đặt vào data-state, CSS tự ẩn/hiện mặt, tay, bong bóng, laptop theo trạng thái.
// co: chiều rộng hình (px).
// Hình chỉ để trang trí (chữ "Moki" luôn ở cạnh) nên aria-hidden, trình đọc màn hình bỏ qua.

// Thân blob dùng 2 lần: vẽ thân và làm khung cắt cho các vệt sáng bên trong
const THAN =
  "M140 76 C86 76 53 119 53 165 C49 201 72 223 108 224 Q140 227 172 224 C208 223 231 201 227 165 C227 119 194 76 140 76Z";

export default function HinhMoki({ trangThai = "idle", co = 40 }) {
  // Mã riêng cho mỗi hình: có 2 hình Moki cùng lúc thì gradient không lấy nhầm của nhau
  const ma = "moki" + useId().replace(/:/g, "");
  const nen = `url(#${ma}-nen)`; // màu thân blob

  return (
    <svg
      className="hinh-moki"
      data-state={trangThai}
      viewBox="0 0 280 270"
      width={co}
      height={(co * 270) / 280}
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <linearGradient id={`${ma}-nen`} x1="0%" x2="80%" y1="0%" y2="100%">
          <stop stopColor="#baf9b0" stopOpacity=".82" />
          <stop offset=".55" stopColor="#82e986" stopOpacity=".76" />
          <stop offset="1" stopColor="#45cc73" stopOpacity=".78" />
        </linearGradient>
        <linearGradient id={`${ma}-la`} x2="70%" y2="100%">
          <stop stopColor="#9af376" />
          <stop offset="1" stopColor="#47c85c" />
        </linearGradient>
        <linearGradient id={`${ma}-vien`} x2="0%" y2="100%">
          <stop stopColor="#d8ffcb" stopOpacity=".8" />
          <stop offset="1" stopColor="#45cc73" stopOpacity=".55" />
        </linearGradient>
        <radialGradient id={`${ma}-sang`}>
          <stop stopColor="#ddffcb" stopOpacity=".45" />
          <stop offset="1" stopColor="#d7ffbf" stopOpacity="0" />
        </radialGradient>
        <clipPath id={`${ma}-cat`}>
          <path d={THAN} />
        </clipPath>
      </defs>

      {/* Bóng dưới chân */}
      <ellipse
        className="hm-bong"
        cx="140"
        cy="228"
        fill="#44ad65"
        opacity=".32"
        rx="89"
        ry="10"
      />

      <g className="hm-than">
        {/* Chỏm lá trên đầu */}
        <g className="hm-la">
          <path
            d="M140 80 C124 67 99 75 103 55 C107 38 132 44 140 60 C143 43 155 32 167 43 C181 58 162 72 140 80Z"
            fill={`url(#${ma}-la)`}
            stroke="#62d975"
            strokeOpacity=".6"
          />
        </g>
        <path
          d={THAN}
          fill={nen}
          stroke={`url(#${ma}-vien)`}
          strokeWidth="1.5"
        />
        {/* Vệt sáng trong thân, cắt theo hình thân */}
        <g clipPath={`url(#${ma}-cat)`}>
          <ellipse
            cx="139"
            cy="156"
            fill={`url(#${ma}-sang)`}
            rx="89"
            ry="75"
          />
          <ellipse
            cx="140"
            cy="220"
            fill="#39c976"
            opacity=".15"
            rx="85"
            ry="25"
          />
          <path
            d="M65 193 Q140 239 215 193 Q205 229 140 229 Q75 229 65 193Z"
            fill="#58d677"
            opacity=".2"
          />
          <path
            d="M78 123 C80 109 98 94 110 95 C122 98 103 111 92 123 C86 129 77 131 78 123Z"
            fill="#f1ffe6"
            opacity=".85"
          />
        </g>
        {/* Hai tay */}
        <path
          className="hm-tay-trai"
          d="M66 158 C48 164 35 185 46 193 C55 201 69 191 76 180"
          fill={nen}
          stroke="#54cc72"
          strokeLinecap="round"
          strokeOpacity=".7"
          strokeWidth="1.4"
        />
        <path
          className="hm-tay-phai"
          d="M214 158 C232 164 245 185 234 193 C225 201 211 191 204 180"
          fill={nen}
          stroke="#54cc72"
          strokeLinecap="round"
          strokeOpacity=".7"
          strokeWidth="1.4"
        />
        {/* Mắt mở (chớp mắt) */}
        <g className="hm-mat" fill="#153c2b">
          <ellipse
            className="hm-con-nguoi"
            cx="111"
            cy="145"
            rx="6.5"
            ry="10"
          />
          <ellipse
            className="hm-con-nguoi"
            cx="169"
            cy="145"
            rx="6.5"
            ry="10"
          />
        </g>
        {/* Miệng bình thường (nghỉ) */}
        <path
          className="hm-binh-thuong"
          d="M131 155 Q140 166 149 155"
          fill="none"
          stroke="#153c2b"
          strokeLinecap="round"
          strokeWidth="3.8"
        />
        {/* Cười: mắt cong, má hồng, miệng mở */}
        <g className="hm-happy">
          <path
            d="M101 145 Q111 129 121 145 M159 145 Q169 129 179 145"
            fill="none"
            stroke="#153c2b"
            strokeLinecap="round"
            strokeWidth="4.5"
          />
          <ellipse
            cx="98"
            cy="159"
            fill="#e1ffc7"
            opacity=".8"
            rx="10"
            ry="5"
          />
          <ellipse
            cx="182"
            cy="159"
            fill="#e1ffc7"
            opacity=".8"
            rx="10"
            ry="5"
          />
          <path
            d="M123 153 Q140 150 157 153 Q155 177 140 178 Q125 177 123 153Z"
            fill="#743b33"
          />
          <path
            d="M129 171 Q140 158 151 171 Q140 185 129 171Z"
            fill="#fa8b8d"
          />
        </g>
        {/* Suy nghĩ: miệng chu, tay chống cằm */}
        <g className="hm-thinking">
          <path
            d="M134 158 Q140 151 146 158"
            fill="none"
            stroke="#153c2b"
            strokeLinecap="round"
            strokeWidth="3.5"
          />
          <path
            d="M205 190 Q192 165 172 171 Q159 179 177 194"
            fill={nen}
            stroke="#53c66b"
            strokeLinecap="round"
            strokeWidth="2.5"
          />
        </g>
        {/* Làm việc: miệng mở, hai tay gõ phím */}
        <g className="hm-working">
          <path
            d="M129 154 Q140 153 151 154 Q149 170 140 170 Q131 170 129 154Z"
            fill="#743b33"
          />
          <path
            d="M134 165 Q140 160 146 165 Q140 174 134 165Z"
            fill="#fa8b8d"
          />
          <ellipse
            className="hm-go-trai"
            cx="102"
            cy="193"
            fill={nen}
            rx="17"
            ry="11"
            stroke="#54cc72"
          />
          <ellipse
            className="hm-go-phai"
            cx="178"
            cy="193"
            fill={nen}
            rx="17"
            ry="11"
            stroke="#54cc72"
          />
        </g>
      </g>

      {/* Bong bóng ý nghĩ (suy nghĩ) */}
      <g className="hm-thinking" fill="#75d68b">
        <circle className="hm-cham" cx="203" cy="62" r="5" />
        <circle className="hm-cham hm-cham-2" cx="218" cy="47" r="8" />
        <circle className="hm-cham hm-cham-3" cx="239" cy="29" r="12" />
      </g>
      {/* Tia lấp lánh (cười) */}
      <g
        className="hm-happy hm-lap-lanh"
        fill="none"
        stroke="#f5bd4c"
        strokeLinecap="round"
        strokeWidth="5.5"
      >
        <path d="M222 74 L228 61 M235 83 L247 75 M239 96 L253 96" />
      </g>
      {/* Laptop + ba chấm đang chạy (làm việc) */}
      <g className="hm-working">
        <path
          d="M94 181 H193 Q201 181 199 189 L191 220 H85 L91 186 Q92 181 94 181Z"
          fill="#a8b3c2"
          stroke="#e5eaf1"
          strokeWidth="2"
        />
        <path
          d="M78 220 H195 Q200 220 196 226 H84 Q78 226 78 220Z"
          fill="#7c8d9e"
        />
        <circle cx="144" cy="202" fill="#edf2f7" r="8" />
        <g fill="#f5bd4c">
          <circle className="hm-cham" cx="225" cy="119" r="3.5" />
          <circle className="hm-cham hm-cham-2" cx="237" cy="111" r="3.5" />
          <circle className="hm-cham hm-cham-3" cx="249" cy="119" r="3.5" />
        </g>
      </g>
    </svg>
  );
}
