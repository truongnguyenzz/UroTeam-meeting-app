import React, { useEffect, useState } from 'react'
import {
  ArrowLeft,
  CheckCircle2,
  ClipboardList,
  Cpu,
  Download,
  Loader2,
  RefreshCw,
  Sparkles,
} from 'lucide-react'
import AudioPlayer from '../components/AudioPlayer'
import TranscriptEditor from '../components/TranscriptEditor'
import { api } from '../services/api'
import { formatDateTime } from '../utils/format'

export default function MeetingDetail({ meetingId, onBack }) {
  const [meeting, setMeeting] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [resummarizing, setResummarizing] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [seekRequest, setSeekRequest] = useState(null)
  const [notice, setNotice] = useState('')

  const loadMeeting = async () => {
    try {
      const data = await api.getMeeting(meetingId)
      setMeeting(data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMeeting()
  }, [meetingId])

  // Tự động cập nhật nếu cuộc họp đang chạy AI Pipeline
  useEffect(() => {
    if (!meeting || (meeting.status !== 'pending' && meeting.status !== 'processing')) return
    const timer = setInterval(loadMeeting, 2000)
    return () => clearInterval(timer)
  }, [meeting?.status, meetingId])

  const handleSaveSegments = async (updatedSegments) => {
    setSaving(true)
    try {
      const updated = await api.updateMeeting(meeting.id, { transcript: updatedSegments })
      setMeeting(updated)
      setNotice('Đã lưu thay đổi nội dung kịch bản hội thoại.')
      setTimeout(() => setNotice(''), 3000)
    } finally {
      setSaving(false)
    }
  }

  const handleRenameSpeaker = async (oldName, newName) => {
    const updated = await api.renameSpeaker(meeting.id, oldName, newName)
    setMeeting(updated)
    setNotice(`Đã đổi hàng loạt "${oldName}" thành "${newName}".`)
    setTimeout(() => setNotice(''), 3000)
  }

  const handleResummarize = async () => {
    setResummarizing(true)
    try {
      const updated = await api.resummarizeMeeting(meeting.id)
      setMeeting(updated)
      setNotice(`Đã tạo lại biên bản bằng: ${updated.llm_provider_used} (${updated.llm_model_used}).`)
      setTimeout(() => setNotice(''), 5000)
    } finally {
      setResummarizing(false)
    }
  }

  if (loading || !meeting) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-500">
        <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Đang tải dữ liệu cuộc họp...
      </div>
    )
  }

  const summary = meeting.summary || {}

  return (
    <div className="space-y-5">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-start gap-3">
          <button
            onClick={onBack}
            className="mt-0.5 rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
          >
            <ArrowLeft className="h-4 w-4" />
          </button>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded bg-bsr-navy px-2 py-0.5 font-mono text-xs font-semibold text-white">
                {meeting.meeting_code}
              </span>
              <h1 className="text-lg font-bold text-bsr-navy">{meeting.title}</h1>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              {formatDateTime(meeting.created_at)} • {meeting.location} • Chủ tọa: <strong>{meeting.chairperson}</strong>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handleResummarize}
            disabled={resummarizing || meeting.status !== 'completed'}
            className="inline-flex items-center gap-1.5 rounded-lg border border-bsr-blue/30 bg-blue-50 px-3.5 py-2 text-xs font-semibold text-bsr-blue hover:bg-blue-100 disabled:opacity-50"
          >
            {resummarizing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Tạo lại biên bản AI
          </button>
          <a
            href={api.getDocxExportUrl(meeting.id, true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-bsr-navy px-4 py-2 text-xs font-semibold text-white shadow hover:bg-bsr-blue"
          >
            <Download className="h-4 w-4" />
            Xuất Biên bản (.docx)
          </a>
        </div>
      </div>

      {notice && (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          <CheckCircle2 className="h-4 w-4" /> {notice}
        </div>
      )}

      {(meeting.status === 'pending' || meeting.status === 'processing') && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-5">
          <div className="flex items-center gap-2 text-sm font-bold text-amber-900">
            <RefreshCw className="h-4 w-4 animate-spin" />
            Đang chạy AI Pipeline nội bộ ({meeting.progress}%)...
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-amber-200">
            <div
              className="h-full bg-amber-500 transition-all duration-500"
              style={{ width: `${meeting.progress}%` }}
            />
          </div>
          <p className="mt-2 text-xs text-amber-800">
            Luồng tốc độ cao: Nén MP3 16kHz (~10x nhẹ hơn WAV) → 1-Pass AI (họp ngắn) hoặc Chia đoạn 3 phút chạy song song qua 2 API Gemini (họp dài).
          </p>
        </div>
      )}

      {/* Audio Player */}
      {meeting.audio_url && (
        <AudioPlayer
          audioUrl={meeting.audio_url}
          seekRequest={seekRequest}
          onTimeUpdate={setCurrentTime}
        />
      )}

      {/* Main Split Workspace */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Left: Interactive Transcript */}
        <div className="lg:col-span-6">
          <TranscriptEditor
            segments={meeting.transcript || []}
            currentTime={currentTime}
            onSeek={(time) => setSeekRequest({ time, ts: Date.now() })}
            onSaveSegments={handleSaveSegments}
            onRenameSpeaker={handleRenameSpeaker}
            saving={saving}
          />
        </div>

        {/* Right: Structured Actionable Minutes */}
        <div className="space-y-4 lg:col-span-6">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <ClipboardList className="h-5 w-5 text-bsr-navy" />
                <h2 className="text-sm font-bold text-bsr-navy">Biên bản Chuẩn Hành chính (AI Trích xuất)</h2>
              </div>
              {meeting.llm_provider_used && (
                <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
                  <Cpu className="h-3 w-3 text-bsr-blue" />
                  {meeting.llm_provider_used} ({meeting.llm_model_used})
                </span>
              )}
            </div>

            {/* 1. Tóm tắt tổng quan */}
            <div className="mb-4">
              <h3 className="mb-1.5 text-xs font-bold uppercase tracking-wide text-bsr-blue">
                1. Tóm tắt diễn biến chính
              </h3>
              <p className="rounded-lg bg-slate-50 p-3 text-sm leading-relaxed text-slate-700">
                {summary.executive_summary || 'Chưa có nội dung tóm tắt.'}
              </p>
              {(summary.topics || []).length > 0 && (
                <div className="mt-2.5 space-y-2">
                  {summary.topics.map((t, i) => (
                    <div key={i} className="rounded-lg border border-slate-100 px-3 py-2 text-xs">
                      <span className="font-bold text-slate-800">{t.title}: </span>
                      <span className="text-slate-600">{t.summary}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* 2. Kết luận chủ tọa */}
            <div className="mb-4">
              <h3 className="mb-1.5 text-xs font-bold uppercase tracking-wide text-bsr-blue">
                2. Kết luận & Chỉ đạo của Chủ tọa
              </h3>
              <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                {(summary.conclusions || []).map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            </div>

            {/* 3. Bảng phân công đầu việc */}
            <div>
              <h3 className="mb-2 text-xs font-bold uppercase tracking-wide text-bsr-blue">
                3. Bảng phân công đầu việc (Action Items)
              </h3>
              <div className="overflow-x-auto rounded-lg border border-slate-200">
                <table className="w-full text-left text-xs">
                  <thead className="bg-bsr-navy text-white">
                    <tr>
                      <th className="px-3 py-2">Người phụ trách</th>
                      <th className="px-3 py-2">Nội dung công việc</th>
                      <th className="px-3 py-2">Hạn chót</th>
                      <th className="px-3 py-2">Ưu tiên</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(summary.action_items || []).map((item, i) => (
                      <tr key={i} className="hover:bg-slate-50">
                        <td className="px-3 py-2 font-semibold text-slate-800">{item.assignee}</td>
                        <td className="px-3 py-2 text-slate-700">{item.task}</td>
                        <td className="whitespace-nowrap px-3 py-2 font-medium text-bsr-blue">{item.deadline}</td>
                        <td className="px-3 py-2">
                          <span
                            className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                              item.priority === 'Cao'
                                ? 'bg-red-100 text-red-700'
                                : 'bg-amber-100 text-amber-800'
                            }`}
                          >
                            {item.priority}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Engine Audit Trail */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
            <p className="font-bold text-slate-700">Nhật ký AI Pipeline (Audit Trail):</p>
            <div className="mt-1 grid grid-cols-1 gap-1 sm:grid-cols-3">
              <span>• STT: <strong>{meeting.stt_engine_used || 'N/A'}</strong></span>
              <span>• Diarizer: <strong>{meeting.diarizer_engine_used || 'N/A'}</strong></span>
              <span>• Tổng thời gian xử lý: <strong>{meeting.processing_time_ms ? `${(meeting.processing_time_ms / 1000).toFixed(2)}s` : 'N/A'}</strong></span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
