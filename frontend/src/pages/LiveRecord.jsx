import React, { useEffect, useRef, useState } from 'react'
import { Loader2, Mic, Square, UploadCloud } from 'lucide-react'
import { api } from '../services/api'
import { formatDuration } from '../utils/format'

export default function LiveRecord({ dictionaries, organization, onMeetingCreated }) {
  const [recording, setRecording] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [audioBlob, setAudioBlob] = useState(null)
  const [audioPreviewUrl, setAudioPreviewUrl] = useState('')
  const [title, setTitle] = useState('Họp giao ban nội bộ')
  const [chairperson, setChairperson] = useState('Chủ tọa cuộc họp')
  const [location, setLocation] = useState(organization?.default_location || 'Phòng họp Trung tâm')
  const [dictionaryId, setDictionaryId] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])
  const timerRef = useRef(null)

  useEffect(() => {
    return () => {
      clearInterval(timerRef.current)
      if (audioPreviewUrl) URL.revokeObjectURL(audioPreviewUrl)
    }
  }, [audioPreviewUrl])

  const startRecording = async () => {
    setError('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mr = new MediaRecorder(stream)
      chunksRef.current = []
      mr.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data)
      }
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' })
        setAudioBlob(blob)
        setAudioPreviewUrl(URL.createObjectURL(blob))
        stream.getTracks().forEach((t) => t.stop())
      }
      mr.start()
      mediaRecorderRef.current = mr
      setRecording(true)
      setSeconds(0)
      timerRef.current = setInterval(() => setSeconds((s) => s + 1), 1000)
    } catch (err) {
      setError('Không thể truy cập micro trình duyệt: ' + err.message)
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && recording) {
      mediaRecorderRef.current.stop()
      setRecording(false)
      clearInterval(timerRef.current)
    }
  }

  const handleSubmit = async () => {
    if (!audioBlob) return
    setSubmitting(true)
    setError('')
    try {
      const file = new File([audioBlob], `live_record_${Date.now()}.webm`, { type: 'audio/webm' })
      const fd = new FormData()
      fd.append('file', file)
      fd.append('title', title)
      fd.append('chairperson', chairperson)
      fd.append('location', location)
      if (dictionaryId) fd.append('dictionary_id', dictionaryId)
      const created = await api.uploadMeeting(fd)
      onMeetingCreated(created.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-bsr-navy">Ghi âm cuộc họp trực tiếp (Browser Recorder)</h2>
        <p className="mt-1 text-sm text-slate-500">
          Thu âm trực tiếp từ micro phòng họp, tự động nén tốc độ cao (MP3 16kHz) và chuyển ngay vào AI Pipeline để tạo biên bản.
        </p>

        {error && <div className="mt-4 rounded-lg bg-red-50 p-3 text-xs font-medium text-red-700">{error}</div>}

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-slate-600">Tiêu đề cuộc họp</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Chủ tọa</label>
            <input
              type="text"
              value={chairperson}
              onChange={(e) => setChairperson(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600">Địa điểm</label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-semibold text-slate-600">Bộ từ điển chuyên ngành (tùy chọn)</label>
            <select
              value={dictionaryId}
              onChange={(e) => setDictionaryId(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="">Không áp dụng bộ từ điển riêng (Tổng quát)</option>
              {dictionaries.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-6 flex flex-col items-center justify-center rounded-2xl bg-slate-900 p-8 text-white">
          <div className="mb-4 font-mono text-4xl font-bold tracking-wider">
            {formatDuration(seconds)}
          </div>
          {recording ? (
            <button
              onClick={stopRecording}
              className="inline-flex items-center gap-2 rounded-full bg-red-600 px-6 py-3 text-sm font-bold text-white shadow-lg ring-4 ring-red-500/30 transition hover:bg-red-500"
            >
              <Square className="h-4 w-4 fill-current" /> Dừng ghi âm
            </button>
          ) : (
            <button
              onClick={startRecording}
              className="inline-flex items-center gap-2 rounded-full bg-amber-500 px-6 py-3 text-sm font-bold text-slate-950 shadow-lg transition hover:bg-amber-400"
            >
              <Mic className="h-4 w-4" /> Bắt đầu ghi âm
            </button>
          )}
          <p className="mt-3 text-xs text-slate-400">
            {recording ? 'Đang thu âm trực tiếp... Dữ liệu giữ cục bộ trong trình duyệt.' : 'Nhấn nút để bắt đầu thu âm cuộc họp.'}
          </p>
        </div>

        {audioPreviewUrl && (
          <div className="mt-5 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
            <audio controls src={audioPreviewUrl} className="max-w-full flex-1" />
            <button
              onClick={handleSubmit}
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-lg bg-bsr-navy px-4 py-2.5 text-sm font-semibold text-white hover:bg-bsr-blue disabled:opacity-50"
            >
              {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <UploadCloud className="h-4 w-4" />}
              {submitting ? 'Đang gửi xử lý...' : 'Gửi vào AI Pipeline'}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
