export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
  }
}

async function readDetail(response: Response) {
  try {
    const body: unknown = await response.json()
    const detail = (body as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          const { loc, msg } = item as { loc?: (string | number)[]; msg?: string }
          const field = loc?.filter((part) => part !== 'body').join('.')
          return field ? `${field}: ${msg}` : msg
        })
        .filter(Boolean)
        .join('; ')
    }
  } catch { /* body không phải JSON */ }
  return `Máy chủ trả về lỗi ${response.status}`
}

/** Gọi API JSON. Ném ApiError kèm thông báo `detail` của FastAPI khi lỗi. */
export async function api<T = unknown>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init
  const response = await fetch(path, {
    ...rest,
    headers: { Accept: 'application/json', ...(json !== undefined ? { 'Content-Type': 'application/json' } : {}), ...headers },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  })
  if (!response.ok) throw new ApiError(await readDetail(response), response.status)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export const errorText = (error: unknown) => (error instanceof Error ? error.message : 'Đã có lỗi xảy ra')

/** Chuỗi rỗng → null, để gửi lên API các trường không bắt buộc. */
export const orNull = (value: string) => (value.trim() === '' ? null : value.trim())
export const numOrNull = (value: string) => (value.trim() === '' ? null : Number(value))

export const ROLES = [
  { value: 'COORDINATOR', label: 'Điều phối' },
  { value: 'SECRETARY', label: 'Thư ký' },
  { value: 'MEMBER', label: 'Thành viên' },
] as const
export const roleLabel = (role: string | null | undefined) => ROLES.find((r) => r.value === (role ?? '').toUpperCase())?.label ?? (role || 'Thành viên')
