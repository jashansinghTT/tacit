// Overlay primitives: toasts (shown by Vesper's <Toasts/>) and Dialog.
import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { X } from 'lucide-react'
import { addToast } from '@tenstorrent/vesper/toast'
import { cn } from '@/lib/cn'

type ToastTone = 'info' | 'ok' | 'warn' | 'fault'

const VARIANT = { info: 'default', ok: 'success', warn: 'warning', fault: 'danger' } as const

/** The v1 toast calls, shown through Vesper's toasts. Errors stay until dismissed (design brief 7.8). */
function push(tone: ToastTone, title: string, body?: string) {
  addToast({
    variant: VARIANT[tone],
    timeout: tone === 'fault' ? false : 4500,
    content: (
      <span data-testid="toast" className="flex flex-col gap-vesper-half">
        <span>{title}</span>
        {body && <span className="text-vesper-text-secondary">{body}</span>}
      </span>
    ),
  })
}

export const toast = {
  info: (title: string, body?: string) => push('info', title, body),
  ok: (title: string, body?: string) => push('ok', title, body),
  warn: (title: string, body?: string) => push('warn', title, body),
  error: (title: string, body?: string) => push('fault', title, body),
}

const FOCUSABLE = 'a[href], button:not([disabled]), textarea, input:not([disabled]), select, [tabindex]:not([tabindex="-1"])'

interface DialogProps {
  open: boolean
  onClose: () => void
  title: ReactNode
  description?: ReactNode
  children: ReactNode
  footer?: ReactNode
  size?: 'sm' | 'md' | 'lg' | 'xl'
  testId?: string
}

/** Modal dialog: focus trapped, Escape closes, focus returns to the opener. */
export function Dialog({ open, onClose, title, description, children, footer, size = 'md', testId }: DialogProps) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const opener = document.activeElement as HTMLElement | null
    const el = ref.current
    const first = el?.querySelector<HTMLElement>(FOCUSABLE)
    setTimeout(() => (first ?? el)?.focus(), 20)
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.stopPropagation()
        onClose()
      } else if (e.key === 'Tab' && el) {
        const items = [...el.querySelectorAll<HTMLElement>(FOCUSABLE)]
        if (!items.length) return
        const a = items[0]
        const b = items[items.length - 1]
        if (e.shiftKey && document.activeElement === a) {
          e.preventDefault()
          b.focus()
        } else if (!e.shiftKey && document.activeElement === b) {
          e.preventDefault()
          a.focus()
        }
      }
    }
    document.addEventListener('keydown', onKey)
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = overflow
      opener?.focus?.()
    }
  }, [open, onClose])
  return createPortal(
    <AnimatePresence>
      {open && (
        <div className="tacit-legacy fixed inset-0 z-[70] grid place-items-center bg-transparent p-4">
          <motion.div className="absolute inset-0 bg-ink-950/75 backdrop-blur-sm" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
          <motion.div
            ref={ref}
            role="dialog"
            aria-modal="true"
            aria-label={typeof title === 'string' ? title : undefined}
            tabIndex={-1}
            data-testid={testId}
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.98 }}
            transition={{ type: 'spring', stiffness: 420, damping: 36 }}
            className={cn('relative flex max-h-[calc(100vh-2rem)] w-full flex-col overflow-hidden rounded-xl bg-ink-800 shadow-raised', { sm: 'max-w-sm', md: 'max-w-lg', lg: 'max-w-2xl', xl: 'max-w-4xl' }[size])}
          >
            <header className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
              <div>
                <h2 className="text-[15px] font-medium text-fg">{title}</h2>
                {description && <p className="mt-1 text-[13px] text-fg-subtle">{description}</p>}
              </div>
              <button onClick={onClose} className="rounded-sm p-1 text-fg-subtle hover:bg-white/5 hover:text-fg" aria-label="Close">
                <X className="size-4" />
              </button>
            </header>
            <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">{children}</div>
            {footer && <footer className="flex items-center justify-end gap-2 border-t border-line bg-ink-850 px-5 py-3">{footer}</footer>}
          </motion.div>
        </div>
      )}
    </AnimatePresence>,
    document.body,
  )
}
