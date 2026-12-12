import { useRef, useState, DragEvent, ChangeEvent } from 'react'
import { Upload, FileText, CheckCircle, AlertCircle, Loader2 } from 'lucide-react'
import { useAppState } from '../hooks/useAppState'
import { uploadDocument } from '../api/client'

export default function UploadZone() {
  const { dispatch } = useAppState()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [status, setStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle')
  const [message, setMessage] = useState('')

  async function handleFile(file: File) {
    const allowed = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png', 'image/webp']
    if (!allowed.includes(file.type) && !file.name.match(/\.(pdf|jpg|jpeg|png|webp)$/i)) {
      setStatus('error')
      setMessage('Unsupported file type. Use PDF, JPG, PNG, or WebP.')
      return
    }
    if (file.size > 10 * 1024 * 1024) {
      setStatus('error')
      setMessage('File too large. Maximum 10 MB.')
      return
    }

    setStatus('uploading')
    setMessage(`Uploading "${file.name}"…`)

    try {
      const result = await uploadDocument(file)
      dispatch({ type: 'SET_DOCUMENT', payload: { text: result.text, name: file.name } })
      setStatus('success')
      setMessage(
        `✓ Extracted ${result.blocks_count} blocks via ${result.source === 'aws_textract' ? 'Amazon Textract' : 'Demo OCR'} in ${result.textract_latency_ms}ms`,
      )
    } catch (e) {
      setStatus('error')
      setMessage(e instanceof Error ? e.message : 'Upload failed')
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  function onChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <div
      onDragOver={e => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
      onClick={() => inputRef.current?.click()}
      className={`
        relative border-2 border-dashed rounded-xl p-4 text-center cursor-pointer transition-all duration-200
        ${dragging
          ? 'border-indigo-400 bg-indigo-500/10 scale-[1.01]'
          : status === 'success'
          ? 'border-emerald-500/50 bg-emerald-500/5'
          : status === 'error'
          ? 'border-red-500/50 bg-red-500/5'
          : 'border-slate-600/60 bg-slate-800/40 hover:border-indigo-500/50 hover:bg-slate-800/60'
        }
      `}
    >
      <input
        ref={inputRef}
        type="file"
        className="hidden"
        accept=".pdf,.jpg,.jpeg,.png,.webp"
        onChange={onChange}
      />

      <div className="flex flex-col items-center gap-1.5">
        {status === 'uploading' ? (
          <Loader2 className="w-6 h-6 text-indigo-400 animate-spin" />
        ) : status === 'success' ? (
          <CheckCircle className="w-6 h-6 text-emerald-400" />
        ) : status === 'error' ? (
          <AlertCircle className="w-6 h-6 text-red-400" />
        ) : dragging ? (
          <Upload className="w-6 h-6 text-indigo-400" />
        ) : (
          <FileText className="w-6 h-6 text-slate-500" />
        )}

        <p className="text-xs font-medium text-slate-300">
          {status === 'uploading'
            ? 'Processing…'
            : status === 'success'
            ? 'Document ready'
            : status === 'error'
            ? 'Upload failed'
            : dragging
            ? 'Drop file here'
            : 'Drop PDF / Image or click to upload'}
        </p>

        {message && (
          <p className={`text-xs mt-0.5 ${
            status === 'success' ? 'text-emerald-400' : status === 'error' ? 'text-red-400' : 'text-slate-400'
          }`}>
            {message}
          </p>
        )}

        {status === 'idle' && (
          <p className="text-xs text-slate-500 mt-0.5">PDF, JPG, PNG, WebP · Max 10 MB</p>
        )}
      </div>
    </div>
  )
}
