import { formatShortDate } from "../utils/format";

interface ActivityPoint {
  date: string;
  conversations: number;
  messages: number;
}

export function SevenDayChart({ data }: { data: ActivityPoint[] }) {
  const width = 680;
  const height = 240;
  const padTop = 20;
  const padRight = 20;
  const padBottom = 36;
  const padLeft = 40;

  const innerW = width - padLeft - padRight;
  const innerH = height - padTop - padBottom;
  const maxVal = Math.max(
    4,
    ...data.map((d) => Math.max(d.conversations, d.messages))
  );
  const yTicks = 4;
  const groupW = data.length > 0 ? innerW / data.length : innerW;
  const barW = Math.min(20, groupW * 0.28);

  return (
    <div className="chart-wrap">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        width="100%"
        role="img"
        aria-label="Biểu đồ hội thoại và tin nhắn 7 ngày gần nhất"
      >
        {/* Grid lines */}
        {Array.from({ length: yTicks + 1 }).map((_, idx) => {
          const val = Math.round((maxVal * idx) / yTicks);
          const y = padTop + innerH - (innerH * idx) / yTicks;
          return (
            <g key={idx}>
              <line
                x1={padLeft}
                y1={y}
                x2={width - padRight}
                y2={y}
                stroke="#e2e8f0"
                strokeDasharray={idx === 0 ? undefined : "4 4"}
              />
              <text
                x={padLeft - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#64748b"
              >
                {val}
              </text>
            </g>
          );
        })}

        {/* Bars */}
        {data.map((point, idx) => {
          const cx = padLeft + groupW * idx + groupW / 2;
          const convH = (point.conversations / maxVal) * innerH;
          const msgH = (point.messages / maxVal) * innerH;
          return (
            <g key={point.date}>
              <rect
                x={cx - barW - 2}
                y={padTop + innerH - convH}
                width={barW}
                height={Math.max(convH, 0)}
                rx="4"
                fill="#1d4ed8"
              >
                <title>
                  {formatShortDate(point.date)}: {point.conversations} hội thoại
                </title>
              </rect>
              <rect
                x={cx + 2}
                y={padTop + innerH - msgH}
                width={barW}
                height={Math.max(msgH, 0)}
                rx="4"
                fill="#60a5fa"
              >
                <title>
                  {formatShortDate(point.date)}: {point.messages} tin nhắn
                </title>
              </rect>
              <text
                x={cx}
                y={height - 12}
                textAnchor="middle"
                fontSize="11"
                fill="#475569"
              >
                {formatShortDate(point.date)}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="chart-legend" style={{ marginTop: 8 }}>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: "#1d4ed8" }} />
          Cuộc hội thoại
        </span>
        <span className="legend-item">
          <span className="legend-dot" style={{ background: "#60a5fa" }} />
          Tin nhắn
        </span>
      </div>
    </div>
  );
}
