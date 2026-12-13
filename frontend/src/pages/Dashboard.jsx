import React, { useState } from 'react'
import {
  BookOpen,
  CheckCircle2,
  Clock,
  Cpu,
  FileAudio,
  FileText,
  Loader2,
  ShieldCheck,
  Trash2,
  Upload,
  Zap,
} from 'lucide-react'
import { api } from '../services/api'
import { formatDateTime, formatDuration } from '../utils/format'

export default function Dashboard({
  meetings,
  dictionaries,
  aiHealth,
  onSelectMeeting,
  onRefresh,
}) {
  const org = aiHealth?.organization || {}
  const [showUpload, setShowUpload] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [form, setForm] = useState({
    title: '',
    meeting_code: '',
    location: org.default_location || 'Phòng họp Trung tâm',
    chairperson: 'Chủ tọa cuộc họp',
    secretary: 'Thư ký cuộc họp',
    participants: '',
    dictionary_id: '',
    file: null,
  })
  const [error, setError] = useState('')

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!form.file || !form.title.trim()) {
      setError('Vui lòng nhập tiêu đề và chọn file ghi âm (.wav, .mp3, .m4a, .webm).')
      return
    }
    setError('')
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append('file', form.file)
      fd.append('title', form.title)
      fd.append('meeting_code', form.meeting_code)
      fd.append('location', form.location || org.default_location || 'Phòng họp Trung tâm')
      fd.append('chairperson', form.chairperson)
      fd.append('secretary', form.secretary)
      fd.append('participants', form.participants)
      if (form.dictionary_id) fd.append('dictionary_id', form.dictionary_id)

      const created = await api.uploadMeeting(fd)
      setShowUpload(false)
      setForm({ ...form, title: '', meeting_code: '', participants: '', file: null })
      await onRefresh()
      onSelectMeeting(created.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    if (!window.confirm('Xác nhận xóa cuộc họp này?')) return
    await api.deleteMeeting(id)
    onRefresh()
  }

  const totalHotwords = dictionaries.reduce((acc, d) => acc + (d.term_count || 0), 0)
  const modeLabel =
    aiHealth?.execution_mode === 'strict_offline'
      ? '100% On-Premise (Air-gapped)'
      : aiHealth?.execution_mode === 'gemini_first'
      ? 'Gemini x2 Song song -> Local'
      : 'Local First -> Gemini x2'

  return (
    <div className="space-y-6">
      {/* Header banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-gradient-to-r from-bsr-navy via-bsr-blue to-slate-800 p-6 text-white shadow-md">
        <div>
          <div className="mb-1 inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-300" />
            NỀN TẢNG QUẢN TRỊ CUỘC HỌP DOANH NGHIỆP • ĐA NGÀNH NGHỀ
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Trợ lý AI Ghi chép & Biên bản Cuộc họp</h1>
          <p className="mt-1 text-sm text-blue-100">
            Chuyển đổi giọng nói tốc độ cao, tùy biến từ điển chuyên ngành theo tổ chức, phân tách người nói & xuất Biên bản .docx chuẩn hành chính.
          </p>
        </div>
        <button
          onClick={() => setShowUpload((v) => !v)}
          className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-5 py-3 text-sm font-bold text-slate-950 shadow transition hover:bg-amber-400"
        >
          <Upload className="h-4 w-4" />
          Tải file ghi âm mới
        </button>
      </div>

      {/* KPI cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase">Cuộc họp đã lưu</span>
            <FileAudio className="h-4 w-4 text-bsr-blue" />
          </div>
          <p className="mt-2 text-2xl font-bold text-bsr-navy">{meetings.length}</p>
          <p className="text-xs text-slate-500">Lưu trữ bảo mật trên hạ tầng nội bộ</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase">Từ điển chuyên ngành</span>
            <BookOpen className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold text-bsr-navy">{totalHotwords}</p>
          <p className="text-xs text-slate-500">{dictionaries.length} bộ từ điển tùy biến</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase">Chế độ AI Router</span>
            <Cpu className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 text-sm font-bold text-bsr-navy">{modeLabel}</p>
          <p className="text-xs text-slate-500">2x {aiHealth?.gemini_shared_model || 'gemini-3.5-flash-lite'} (1-Pass & Parallel)</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-semibold uppercase">Chuẩn đầu ra</span>
            <FileText className="h-4 w-4 text-purple-600" />
          </div>
          <p className="mt-2 text-sm font-bold text-bsr-navy">Biên bản .DOCX (NĐ 30)</p>
          <p className="text-xs text-slate-500">Tự động hóa ~80% khâu tổng hợp</p>
        </div>
      </div>

      {/* Upload Form */}
      {showUpload && (
        <form
          onSubmit={handleUpload}
          className="rounded-2xl border-2 border-dashed border-bsr-blue/40 bg-white p-6 shadow-sm"
        >
          <h2 className="mb-4 text-base font-bold text-bsr-navy">Tải lên bản ghi âm cuộc họp mới</h2>
          {error && <div className="mb-3 rounded-lg bg-red-50 p-3 text-xs font-medium text-red-700">{error}</div>}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Tiêu đề cuộc họp *</label>
              <input
                type="text"
                required
                placeholder="VD: Họp giao ban kế hoạch sản xuất / kinh doanh quý IV"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Số hiệu biên bản</label>
              <input
                type="text"
                placeholder={`VD: ${org.doc_prefix || 'BB-HỌP'}-012`}
                value={form.meeting_code}
                onChange={(e) => setForm({ ...form, meeting_code: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Chủ tọa</label>
              <input
                type="text"
                value={form.chairperson}
                onChange={(e) => setForm({ ...form, chairperson: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Bộ từ điển nóng áp dụng</label>
              <select
                value={form.dictionary_id}
                onChange={(e) => setForm({ ...form, dictionary_id: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Không dùng bộ từ điển riêng (Tổng quát)</option>
                {dictionaries.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.term_count} từ)
                  </option>
                ))}
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                File ghi âm (.wav, .mp3, .m4a, .webm, .ogg) *
              </label>
              <input
                type="file"
                accept=".wav,.mp3,.m4a,.webm,.ogg,.flac"
                required
                onChange={(e) => setForm({ ...form, file: e.target.files?.[0] || null })}
                className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowUpload(false)}
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
            >
              Hủy
            </button>
            <button
              type="submit"
              disabled={uploading}
              className="inline-flex items-center gap-2 rounded-lg bg-bsr-navy px-5 py-2 text-sm font-semibold text-white hover:bg-bsr-blue disabled:opacity-50"
            >
              {uploading && <Loader2 className="h-4 w-4 animate-spin" />}
              {uploading ? 'Đang tải & khởi chạy AI...' : 'Bắt đầu phân tích AI'}
            </button>
          </div>
        </form>
      )}

      {/* Meetings List */}
      <div className="rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-bold text-bsr-navy">Danh sách cuộc họp & Biên bản nội bộ</h2>
        </div>
        <div className="divide-y divide-slate-100">
          {meetings.map((m) => (
            <div
              key={m.id}
              onClick={() => onSelectMeeting(m.id)}
              className="flex cursor-pointer flex-wrap items-center justify-between gap-4 px-5 py-4 transition hover:bg-blue-50/40"
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-bsr-navy">
                    {m.meeting_code}
                  </span>
                  <h3 className="truncate text-sm font-bold text-slate-800">{m.title}</h3>
                </div>
                <div className="mt-1.5 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" /> {formatDateTime(m.created_at)}
                  </span>
                  <span>Thời lượng: {formatDuration(m.duration_seconds)}</span>
                  <span>Chủ tọa: {m.chairperson}</span>
                  {m.processing_time_ms > 0 && (
                    <span className="inline-flex items-center gap-1 rounded bg-emerald-50 px-2 py-0.5 font-medium text-emerald-700">
                      <Zap className="h-3 w-3" /> {(m.processing_time_ms / 1000).toFixed(1)}s
                    </span>
                  )}
                  {m.llm_provider_used && (
                    <span className="rounded bg-blue-50 px-2 py-0.5 font-medium text-bsr-blue">
                      AI: {m.llm_provider_used}
                    </span>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-3">
                {m.status === 'completed' ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Hoàn tất
                  </span>
                ) : m.status === 'failed' ? (
                  <span className="rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700">Lỗi</span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" /> Đang xử lý ({m.progress}%)
                  </span>
                )}
                <button
                  onClick={(e) => handleDelete(e, m.id)}
                  className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  title="Xóa cuộc họp"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
          {meetings.length === 0 && (
            <div className="p-10 text-center text-sm text-slate-500">
              Chưa có cuộc họp nào. Nhấn &quot;Tải file ghi âm mới&quot; hoặc chuyển sang tab &quot;Ghi âm trực tiếp&quot;.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
