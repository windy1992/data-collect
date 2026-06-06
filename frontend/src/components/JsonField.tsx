import { Input } from 'antd'

interface Props {
  value?: any
  onChange?: (v: any) => void
  rows?: number
  placeholder?: string
}

// 受控 JSON 文本域: 内部维护字符串, 失焦/变更时尝试解析为对象。
export default function JsonField({ value, onChange, rows = 6, placeholder }: Props) {
  const text =
    typeof value === 'string' ? value : JSON.stringify(value ?? {}, null, 2)

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const raw = e.target.value
    try {
      const parsed = JSON.parse(raw)
      onChange?.(parsed)
    } catch {
      // 解析失败时保留原始字符串, 由表单校验提示
      onChange?.(raw)
    }
  }

  return (
    <Input.TextArea
      rows={rows}
      value={text}
      onChange={handleChange}
      placeholder={placeholder}
      style={{ fontFamily: 'monospace' }}
    />
  )
}
