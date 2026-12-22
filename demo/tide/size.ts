const units = ["B", "KB", "MB", "GB"];

/** A byte count the way a person would say it. */
export function humanSize(bytes: number): string {
  let unit = 0;
  while (bytes > 1024 && unit < units.length - 1) {
    bytes /= 1024;
    unit += 1;
  }
  return `${Math.round(bytes * 10) / 10} ${units[unit]}`;
}
