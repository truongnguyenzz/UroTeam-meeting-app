import React, { useState } from 'react'
import { BookOpen, Plus, Trash2, Upload, UserCheck } from 'lucide-react'
import { api } from '../services/api'

export default function DictionaryAndVoiceprint({
  dictionaries,
  voiceprints,
  onRefresh,
}) {
  const [dictName, setDictName] = useState('')
  const [dictCategory, setDictCategory] = useState('Đa ngành')
  const [dictTermsText, setDictTermsText] = useState('')
  const [dictFile, setDictFile] = useState(null)

  const [vpName, setVpName] = useState('')
  const [vpRole, setVpRole] = useState('')
  const [vpDept, setVpDept] = useState('')
  const [vpFile, setVpFile] = useState(null)

  const [msg, setMsg] = useState('')

  const handleCreateDict = async (e) => {
    e.preventDefault()
    if (!dictName.trim()) return
    if (dictFile) {
      const fd = new FormData()
      fd.append('file', dictFile)
      fd.append('name', dictName)
      fd.append('category', dictCategory)
      await api.uploadDictionaryFile(fd)
    } else {
      const terms = dictTermsText
        .split(/[\n,]/)
        .map((s) => s.trim())
        .filter(Boolean)
      await api.createDictionary({ name: dictName, category: dictCategory, terms })
    }
    setDictName('')
    setDictTermsText('')
    setDictFile(null)
    setMsg('Đã thêm bộ từ điển nóng chuyên ngành mới.')
    onRefresh()
  }

  const handleRegisterVp = async (e) => {
    e.preventDefault()
    if (!vpName.trim()) return
    const fd = new FormData()
    fd.append('full_name', vpName)
    fd.append('role', vpRole)
    fd.append('department', vpDept)
    if (vpFile) fd.append('sample_audio', vpFile)
    await api.registerVoiceprint(fd)
    setVpName('')
    setVpRole('')
    setVpDept('')
    setVpFile(null)
    setMsg('Đã đăng ký mẫu giọng nói vào kho Voiceprint nội bộ.')
    onRefresh()
  }

  return (
    <div className="space-y-6">
      {msg && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
          {msg}
        </div>
      )}

      {/* Section 1: Custom Hotwords */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-5">
          <div className="mb-3 flex items-center gap-2 text-bsr-navy">
            <BookOpen className="h-5 w-5" />
            <h2 className="text-base font-bold">Thêm Bộ từ điển nóng (Custom Hotwords)</h2>
          </div>
          <p className="mb-4 text-xs text-slate-500">
            Tùy biến thuật ngữ đặc thù theo ngành nghề (Tài chính, CNTT, Sản xuất, Y tế, Xây dựng...) hoặc tải file{' '}
            <code>.txt</code> / <code>.csv</code> để ép AI nhận diện chính xác.
          </p>
          <form onSubmit={handleCreateDict} className="space-y-3">
            <input
              type="text"
              required
              placeholder="Tên bộ từ điển (VD: Thuật ngữ Tài chính / Dự án ERP)"
              value={dictName}
              onChange={(e) => setDictName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Lĩnh vực (VD: Công nghệ, Tài chính, Sản xuất...)"
              value={dictCategory}
              onChange={(e) => setDictCategory(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              rows={3}
              placeholder="Danh sách thuật ngữ (phân cách bằng dấu phẩy hoặc xuống dòng): KPI, OKR, SLA, ERP, EBITDA..."
              value={dictTermsText}
              onChange={(e) => setDictTermsText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                Hoặc tải file từ điển (.txt / .csv):
              </label>
              <input
                type="file"
                accept=".txt,.csv"
                onChange={(e) => setDictFile(e.target.files?.[0] || null)}
                className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs"
              />
            </div>
            <button
              type="submit"
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-bsr-navy py-2.5 text-xs font-bold text-white hover:bg-bsr-blue"
            >
              {dictFile ? <Upload className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
              Lưu bộ từ điển nóng
            </button>
          </form>
        </div>

        <div className="space-y-3 lg:col-span-7">
          {dictionaries.map((d) => (
            <div key={d.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="rounded bg-blue-50 px-2 py-0.5 text-[11px] font-semibold text-bsr-blue">
                    {d.category} • {d.term_count} thuật ngữ
                  </span>
                  <h3 className="mt-1 text-sm font-bold text-bsr-navy">{d.name}</h3>
                  <p className="text-xs text-slate-500">{d.description}</p>
                </div>
                <button
                  onClick={async () => {
                    await api.deleteDictionary(d.id)
                    onRefresh()
                  }}
                  className="rounded p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {d.terms.map((t, i) => (
                  <span
                    key={i}
                    className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-xs font-medium text-slate-700"
                  >
                    {t}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Section 2: Voiceprint Registry */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-5">
          <div className="mb-3 flex items-center gap-2 text-bsr-navy">
            <UserCheck className="h-5 w-5" />
            <h2 className="text-base font-bold">Đăng ký Kho Mẫu giọng nói (Voiceprint)</h2>
          </div>
          <p className="mb-4 text-xs text-slate-500">
            Lưu đặc trưng giọng nói lãnh đạo & nhân sự chủ chốt để hệ thống tự động điền họ tên thay vì{' '}
            <code>Speaker 1, 2</code>.
          </p>
          <form onSubmit={handleRegisterVp} className="space-y-3">
            <input
              type="text"
              required
              placeholder="Họ và tên nhân sự"
              value={vpName}
              onChange={(e) => setVpName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Chức vụ (VD: Giám đốc Điều hành / Trưởng phòng)"
              value={vpRole}
              onChange={(e) => setVpRole(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Phòng ban / Bộ phận"
              value={vpDept}
              onChange={(e) => setVpDept(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">
                File mẫu giọng nói 10-30s (.wav, .mp3):
              </label>
              <input
                type="file"
                accept=".wav,.mp3,.m4a,.webm"
                onChange={(e) => setVpFile(e.target.files?.[0] || null)}
                className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs"
              />
            </div>
            <button
              type="submit"
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-700 py-2.5 text-xs font-bold text-white hover:bg-emerald-800"
            >
              <Plus className="h-4 w-4" /> Đăng ký Voiceprint
            </button>
          </form>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-7">
          <h3 className="mb-3 text-sm font-bold text-bsr-navy">
            Danh sách Voiceprint đã đăng ký ({voiceprints.length})
          </h3>
          <div className="divide-y divide-slate-100">
            {voiceprints.map((vp) => (
              <div key={vp.id} className="flex items-center justify-between py-3">
                <div>
                  <p className="text-sm font-bold text-slate-800">{vp.full_name}</p>
                  <p className="text-xs text-slate-500">
                    {vp.role} {vp.department ? `• ${vp.department}` : ''}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                    Vector sẵn sàng
                  </span>
                  <button
                    onClick={async () => {
                      await api.deleteVoiceprint(vp.id)
                      onRefresh()
                    }}
                    className="rounded p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
            {voiceprints.length === 0 && (
              <p className="py-6 text-center text-xs text-slate-400">
                Chưa có mẫu giọng nói nào. Bạn có thể đăng ký ở khung bên trái.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
