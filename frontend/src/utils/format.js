/**
 * ISO 타임스탬프를 읽기 좋은 형식으로 변환
 * @param {string} dateStr - ISO 8601 형식 문자열
 * @param {boolean} showTime - 시간 포함 여부 (기본: true)
 * @returns {string} 포맷된 날짜 문자열
 */
export function formatDate(dateStr, showTime = true) {
  if (!dateStr) return '-'
  try {
    const d = new Date(dateStr)
    if (isNaN(d.getTime())) return dateStr
    const yyyy = d.getFullYear()
    const mm = String(d.getMonth() + 1).padStart(2, '0')
    const dd = String(d.getDate()).padStart(2, '0')
    if (!showTime) return `${yyyy}-${mm}-${dd}`
    const hh = String(d.getHours()).padStart(2, '0')
    const mi = String(d.getMinutes()).padStart(2, '0')
    return `${yyyy}-${mm}-${dd} ${hh}:${mi}`
  } catch {
    return dateStr
  }
}
