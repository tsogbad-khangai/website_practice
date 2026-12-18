// Display labels only. Which changes are allowed is decided by the backend.
export const STATUS_OPTIONS: { value: string; label: string }[] = [
  { value: "applied", label: "応募" },
  { value: "screening", label: "書類選考" },
  { value: "interview", label: "面接" },
  { value: "offer", label: "内定" },
  { value: "rejected", label: "不採用" },
];

export function statusLabel(value: string): string {
  return STATUS_OPTIONS.find((o) => o.value === value)?.label ?? value;
}
