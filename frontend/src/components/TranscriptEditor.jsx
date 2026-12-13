import React, { useMemo, useState } from 'react'
import { Check, Edit3, PlayCircle, Save, Users } from 'lucide-react'
import { formatDuration, getSpeakerColor } from '../utils/format'

export default function TranscriptEditor({
  segments,
  currentTime,
  onSeek,
  onSaveSegments,
  onRenameSpeaker,
  saving,
}) {
  const [localSegments, setLocalSegments] = useState(segments)
  const [editingIdx, setEditingIdx] = useState(null)
  const [renameTarget, setRenameTarget] = useState('')
  const [renameValue, setRenameValue] = useState('')
  const [dirty, setDirty] = useState(false)

  React.useEffect(() => {
    setLocalSegments(segments)
    setDirty(false)
  }, [segments])

  const speakers = useMemo(
    () => Array.from(new Set(localSegments.map((s) => s.speaker))),
    [localSegments]
  )

  const handleTextChange = (idx, text) => {
    const next = localSegments.map((s, i) => (i === idx ? { ...s, text } : s))
    setLocalSegments(next)
    setDirty(true)
  }

  const handleBulkRename = async (e) => {
    e.preventDefault()
    if (!renameTarget || !renameValue.trim()) return
    await onRenameSpeaker(renameTarget, renameValue.trim())
    setRenameTarget('')
    setRenameValue('')
  }

  return (
    <div className="flex flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-4 py-3">
        <div>
          <h3 className="text-sm font-bold text-bsr-navy">Kịch bản hội thoại đồng bộ sóng âm (Transcript)</h3>
          <p className="text-xs text-slate-500">{localSegments.length} đoạn phát biểu • {speakers.length} người nói</p>
        </div>
        {dirty && (
          <button
            onClick={() => onSaveSegments(localSegments)}
            disabled={saving}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
          >
            <Save className="h-3.5 w-3.5" />
            {saving ? 'Đang lưu...' : 'Lưu chỉnh sửa'}
          </button>
        )}
      </div>

      {/* Đổi tên hàng loạt người nói */}
      <div className="border-b border-slate-100 bg-slate-50 px-4 py-2.5">
        <form onSubmit={handleBulkRename} className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1 font-semibold text-slate-600">
            <Users className="h-3.5 w-3.5" /> Đổi tên nhanh người nói:
          </span>
          <select
            value={renameTarget}
            onChange={(e) => setRenameTarget(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs"
          >
            <option value="">-- Chọn nhãn hiện tại --</option>
            {speakers.map((sp) => (
              <option key={sp} value={sp}>{sp}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="Nhập họ tên & chức vụ mới..."
            value={renameValue}
            onChange={(e) => setRenameValue(e.target.value)}
            className="min-w-[200px] flex-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs"
          />
          <button
            type="submit"
            disabled={!renameTarget || !renameValue.trim()}
            className="rounded-md bg-bsr-navy px-3 py-1 font-semibold text-white hover:bg-bsr-blue disabled:opacity-40"
          >
            Áp dụng hàng loạt
          </button>
        </form>
      </div>

      {/* Danh sách đoạn hội thoại */}
      <div className="max-h-[540px] divide-y divide-slate-100 overflow-y-auto">
        {localSegments.map((seg, idx) => {
          const isActive = currentTime >= seg.start && currentTime <= seg.end
          const isEditing = editingIdx === idx
          return (
            <div
              key={idx}
              className={`group p-4 transition ${
                isActive ? 'bg-blue-50/70 ring-1 ring-inset ring-blue-200' : 'hover:bg-slate-50'
              }`}
            >
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => onSeek(seg.start)}
                    className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-bsr-navy hover:bg-bsr-navy hover:text-white"
                    title="Nhảy đến mốc thời gian này"
                  >
                    <PlayCircle className="h-3.5 w-3.5" />
                    {formatDuration(seg.start)} - {formatDuration(seg.end)}
                  </button>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${getSpeakerColor(
                      seg.speaker,
                      speakers
                    )}`}
                  >
                    {seg.speaker}
                  </span>
                </div>
                <button
                  onClick={() => setEditingIdx(isEditing ? null : idx)}
                  className="inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs text-slate-500 hover:bg-slate-200 hover:text-slate-800"
                >
                  {isEditing ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Edit3 className="h-3.5 w-3.5" />}
                  {isEditing ? 'Xong' : 'Sửa'}
                </button>
              </div>

              {isEditing ? (
                <textarea
                  rows={3}
                  value={seg.text}
                  onChange={(e) => handleTextChange(idx, e.target.value)}
                  className="w-full rounded-lg border border-blue-300 bg-white p-2 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-bsr-blue"
                />
              ) : (
                <p
                  onClick={() => onSeek(seg.start)}
                  className="cursor-pointer text-sm leading-relaxed text-slate-700"
                >
                  {seg.text}
                </p>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
