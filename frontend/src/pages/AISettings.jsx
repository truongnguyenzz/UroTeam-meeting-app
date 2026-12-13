import React, { useEffect, useState } from 'react'
import { Building2, CheckCircle2, Cpu, KeyRound, Loader2, Save, ShieldAlert, ShieldCheck, Zap } from 'lucide-react'
import { api } from '../services/api'

const INDUSTRY_PRESETS = [
  'Đa ngành / Quản trị Doanh nghiệp',
  'Công nghệ Thông tin & Phần mềm',
  'Tài chính - Ngân hàng & Bảo hiểm',
  'Sản xuất, Công nghiệp & Năng lượng',
  'Xây dựng, Hạ tầng & Bất động sản',
  'Y tế, Dược phẩm & Chăm sóc sức khỏe',
  'Giáo dục, Đào tạo & Cơ quan Nhà nước',
  'Thương mại, Bán lẻ & Logistics',
]

export default function AISettings({ aiHealth, onRefresh }) {
  const [form, setForm] = useState({
    execution_mode: 'hybrid_local_first',
    ollama_base_url: 'http://localhost:11434',
    ollama_model: 'qwen2.5:7b-instruct',
    gemini_shared_model: 'gemini-3.5-flash-lite',
    gemini_api_key_1: '',
    gemini_api_key_2: '',
    org_name: 'DOANH NGHIỆP / TỔ CHỨC CỦA BẠN',
    parent_org: '',
    industry: 'Đa ngành / Quản trị Doanh nghiệp',
    default_location: 'Phòng họp Trung tâm',
    doc_prefix: 'BB-HỌP',
    city_name: 'Việt Nam',
  })
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState(null)
  const [savedNotice, setSavedNotice] = useState('')

  useEffect(() => {
    if (!aiHealth) return
    const ollama = aiHealth.providers?.find((p) => p.id === 'local_ollama')
    const org = aiHealth.organization || {}
    setForm((prev) => ({
      ...prev,
      execution_mode: aiHealth.execution_mode || 'hybrid_local_first',
      ollama_base_url: ollama?.base_url || prev.ollama_base_url,
      ollama_model: ollama?.model || prev.ollama_model,
      gemini_shared_model: aiHealth.gemini_shared_model || 'gemini-3.5-flash-lite',
      org_name: org.org_name || prev.org_name,
      parent_org: org.parent_org ?? prev.parent_org,
      industry: org.industry || prev.industry,
      default_location: org.default_location || prev.default_location,
      doc_prefix: org.doc_prefix || prev.doc_prefix,
      city_name: org.city_name || prev.city_name,
    }))
  }, [aiHealth])

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    setSavedNotice('')
    try {
      const payload = {
        execution_mode: form.execution_mode,
        ollama_base_url: form.ollama_base_url,
        ollama_model: form.ollama_model,
        gemini_shared_model: form.gemini_shared_model,
        org_name: form.org_name,
        parent_org: form.parent_org,
        industry: form.industry,
        default_location: form.default_location,
        doc_prefix: form.doc_prefix,
        city_name: form.city_name,
      }
      if (form.gemini_api_key_1.trim()) payload.gemini_api_key_1 = form.gemini_api_key_1.trim()
      if (form.gemini_api_key_2.trim()) payload.gemini_api_key_2 = form.gemini_api_key_2.trim()

      await api.updateAISettings(payload)
      setForm((prev) => ({ ...prev, gemini_api_key_1: '', gemini_api_key_2: '' }))
      setSavedNotice('Đã lưu Hồ sơ Doanh nghiệp & Cấu hình AI Router thành công.')
      await onRefresh()
    } finally {
      setSaving(false)
    }
  }

  const handleTest = async () => {
    setTesting(true)
    setTestResult(null)
    try {
      const res = await api.testAIFailover()
      setTestResult(res)
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Live Health & Speed Architecture Banner */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-bsr-navy">
              Thiết lập Doanh nghiệp & Lõi AI Tăng tốc Song song
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Tự động nén MP3 16kHz (~10x nhẹ hơn WAV), xử lý <strong>1-Pass</strong> cho họp ngắn (&le;3 phút) và{' '}
              <strong>chia đoạn 3 phút chạy song song trên cả 2 API Gemini</strong> ({form.gemini_shared_model}) cho cuộc họp dài 1–3 giờ.
            </p>
          </div>
          <button
            onClick={handleTest}
            disabled={testing}
            className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2.5 text-xs font-bold text-slate-950 shadow hover:bg-amber-400 disabled:opacity-50"
          >
            {testing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Zap className="h-4 w-4" />}
            Kiểm thử kết nối AI
          </button>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-3">
          {(aiHealth?.providers || []).map((p) => (
            <div
              key={p.id}
              className={`rounded-xl border p-4 ${
                p.online ? 'border-emerald-200 bg-emerald-50/40' : 'border-slate-200 bg-slate-50'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-bsr-navy">{p.name}</span>
                {p.online ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                ) : (
                  <ShieldAlert className="h-4 w-4 text-amber-500" />
                )}
              </div>
              <p className="mt-2 font-mono text-xs font-semibold text-bsr-blue">Model: {p.model}</p>
              {p.masked_key && <p className="mt-0.5 font-mono text-[11px] text-slate-500">Key: {p.masked_key}</p>}
              <p className="mt-2 text-xs text-slate-600">{p.status_message}</p>
            </div>
          ))}
        </div>

        {testResult && (
          <div
            className={`mt-4 rounded-xl border p-4 text-xs ${
              testResult.ok
                ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                : 'border-amber-200 bg-amber-50 text-amber-900'
            }`}
          >
            {testResult.ok ? (
              <>
                <p className="font-bold">
                  Thành công! Phản hồi từ: {testResult.provider_used} ({testResult.model_used})
                </p>
                <p className="mt-1 italic">&quot;{testResult.reply}&quot;</p>
              </>
            ) : (
              <>
                <p className="font-bold">Kết quả kiểm thử:</p>
                <p className="mt-1">{testResult.note}</p>
              </>
            )}
          </div>
        )}
      </div>

      {/* Unified Form: Organization Profile + AI Config */}
      <form onSubmit={handleSave} className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        {savedNotice && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">
            {savedNotice}
          </div>
        )}

        {/* Section A: Organization Profile */}
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
          <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase text-bsr-navy">
            <Building2 className="h-4 w-4 text-bsr-blue" />
            1. Hồ sơ Doanh nghiệp / Tổ chức (Áp dụng cho Ngữ cảnh AI & Biểu mẫu Word .docx)
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Tên Doanh nghiệp / Đơn vị</label>
              <input
                type="text"
                value={form.org_name}
                onChange={(e) => setForm({ ...form, org_name: e.target.value })}
                placeholder="VD: Công ty Cổ phần ABC"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Đơn vị chủ quản (nếu có)</label>
              <input
                type="text"
                value={form.parent_org}
                onChange={(e) => setForm({ ...form, parent_org: e.target.value })}
                placeholder="VD: Tập đoàn XYZ (có thể để trống)"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Lĩnh vực hoạt động</label>
              <select
                value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {INDUSTRY_PRESETS.map((ind) => (
                  <option key={ind} value={ind}>{ind}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Địa điểm họp mặc định</label>
              <input
                type="text"
                value={form.default_location}
                onChange={(e) => setForm({ ...form, default_location: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Tiền tố số hiệu biên bản</label>
              <input
                type="text"
                value={form.doc_prefix}
                onChange={(e) => setForm({ ...form, doc_prefix: e.target.value })}
                placeholder="VD: BB-HỌP"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Địa danh hành chính (.docx)</label>
              <input
                type="text"
                value={form.city_name}
                onChange={(e) => setForm({ ...form, city_name: e.target.value })}
                placeholder="VD: Hà Nội / TP. Hồ Chí Minh / Đà Nẵng"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>

        {/* Section B: AI Routing Mode */}
        <div>
          <label className="mb-2 block text-xs font-bold uppercase text-bsr-navy">
            2. Chế độ điều phối AI & Bảo mật dữ liệu
          </label>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {[
              {
                id: 'strict_offline',
                title: 'Strict Offline (Air-gapped 100%)',
                desc: 'Chỉ dùng Local Ollama & Faster-Whisper. Chặn hoàn toàn kết nối ra ngoài.',
                icon: ShieldCheck,
              },
              {
                id: 'hybrid_local_first',
                title: 'Local First → Gemini x2 Failover',
                desc: 'Ưu tiên Local AI; tự động dự phòng sang Gemini #1 → #2 khi Local bận/tắt.',
                icon: Cpu,
              },
              {
                id: 'gemini_first',
                title: 'Gemini x2 Song song → Local',
                desc: 'Tốc độ tối đa: 1-Pass cho họp ngắn, chạy song song 2 Key cho họp dài 1–3 giờ.',
                icon: Zap,
              },
            ].map((opt) => {
              const Icon = opt.icon
              const active = form.execution_mode === opt.id
              return (
                <button
                  type="button"
                  key={opt.id}
                  onClick={() => setForm({ ...form, execution_mode: opt.id })}
                  className={`rounded-xl border p-3.5 text-left transition ${
                    active
                      ? 'border-bsr-navy bg-blue-50/70 ring-1 ring-bsr-navy'
                      : 'border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center gap-2 text-xs font-bold text-bsr-navy">
                    <Icon className="h-4 w-4 text-bsr-blue" /> {opt.title}
                  </div>
                  <p className="mt-1 text-[11px] text-slate-600">{opt.desc}</p>
                </button>
              )
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Local Ollama URL</label>
            <input
              type="text"
              value={form.ollama_base_url}
              onChange={(e) => setForm({ ...form, ollama_base_url: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-700">Local Ollama Model</label>
            <input
              type="text"
              value={form.ollama_model}
              onChange={(e) => setForm({ ...form, ollama_model: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="rounded-xl border border-blue-200 bg-blue-50/40 p-4">
          <div className="mb-3 flex items-center gap-2 text-xs font-bold uppercase text-bsr-navy">
            <KeyRound className="h-4 w-4 text-bsr-blue" />
            3. Cụm 2 API Gemini (Chạy song song & dự phòng — Model dùng chung: gemini-3.5-flash-lite)
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Model dùng chung</label>
              <input
                type="text"
                value={form.gemini_shared_model}
                onChange={(e) => setForm({ ...form, gemini_shared_model: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm font-semibold text-bsr-blue"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Gemini API Key #1</label>
              <input
                type="password"
                placeholder="Nhập mới để cập nhật Key #1..."
                value={form.gemini_api_key_1}
                onChange={(e) => setForm({ ...form, gemini_api_key_1: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">Gemini API Key #2</label>
              <input
                type="password"
                placeholder="Nhập mới để cập nhật Key #2..."
                value={form.gemini_api_key_2}
                onChange={(e) => setForm({ ...form, gemini_api_key_2: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-xl bg-bsr-navy px-5 py-2.5 text-sm font-bold text-white hover:bg-bsr-blue disabled:opacity-50"
          >
            <Save className="h-4 w-4" />
            {saving ? 'Đang lưu...' : 'Lưu toàn bộ thiết lập'}
          </button>
        </div>
      </form>
    </div>
  )
}
