import { useState, type KeyboardEvent } from 'react'

interface Props {
  value: string[]
  onChange: (next: string[]) => void
  placeholder: string
  tone: 'care' | 'ignore'
  max?: number
}

export default function ChipInput({ value, onChange, placeholder, tone, max = 8 }: Props) {
  const [draft, setDraft] = useState('')

  const add = () => {
    const item = draft.trim()
    if (item && !value.includes(item) && value.length < max) onChange([...value, item])
    setDraft('')
  }

  const onKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      add()
    } else if (e.key === 'Backspace' && !draft && value.length) {
      onChange(value.slice(0, -1))
    }
  }

  return (
    <div className="chip-input">
      {value.map((item) => (
        <span key={item} className={`chip ${tone}`}>
          {item}
          <button type="button" aria-label={`Remove ${item}`} onClick={() => onChange(value.filter((v) => v !== item))}>
            ×
          </button>
        </span>
      ))}
      {value.length < max && (
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={onKeyDown}
          onBlur={add}
          placeholder={value.length ? 'Add another…' : placeholder}
        />
      )}
    </div>
  )
}
