import React, { useEffect, useState } from 'react'
import { BookOpen, Building2, Cpu, LayoutDashboard, Mic, ShieldCheck } from 'lucide-react'
import Dashboard from './pages/Dashboard'
import LiveRecord from './pages/LiveRecord'
import MeetingDetail from './pages/MeetingDetail'
import DictionaryAndVoiceprint from './pages/DictionaryAndVoiceprint'
import AISettings from './pages/AISettings'
import { api } from './services/api'

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard')
  const [selectedMeetingId, setSelectedMeetingId] = useState(null)
  const [meetings, setMeetings] = useState([])
  const [dictionaries, setDictionaries] = useState([])
  const [voiceprints, setVoiceprints] = useState([])
  const [aiHealth, setAiHealth] = useState(null)

  const refreshAll = async () => {
    try {
      const [m, d, v, ai] = await Promise.all([
        api.listMeetings(),
        api.listDictionaries(),
        api.listVoiceprints(),
        api.getAISettings(),
      ])
      setMeetings(m)
      setDictionaries(d)
      setVoiceprints(v)
      setAiHealth(ai)
    } catch (err) {
      console.error('Lỗi tải dữ liệu:', err)
    }
  }

  useEffect(() => {
    refreshAll()
  }, [])

  // Tự động cập nhật danh sách khi có cuộc họp đang xử lý AI
  useEffect(() => {
    const hasActive = meetings.some((m) => m.status === 'pending' || m.status === 'processing')
    if (!hasActive) return
    const timer = setInterval(refreshAll, 2000)
    return () => clearInterval(timer)
  }, [meetings])

  const org = aiHealth?.organization || {}
  const navItems = [
    { id: 'dashboard', label: 'Tổng quan & Cuộc họp', icon: LayoutDashboard },
    { id: 'record', label: 'Ghi âm trực tiếp', icon: Mic },
    { id: 'dictionary', label: 'Từ điển & Voiceprint', icon: BookOpen },
    { id: 'ai-settings', label: 'Doanh nghiệp & AI', icon: Cpu },
  ]

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      {/* Sidebar */}
      <aside className="flex w-full flex-col bg-bsr-navy text-white md:w-64 md:shrink-0">
        <div className="border-b border-white/10 p-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-500 font-black text-bsr-navy">
              MO
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-extrabold tracking-wide">MEETOPS AI</p>
              <p className="truncate text-[11px] text-blue-200">Enterprise Meeting Suite</p>
            </div>
          </div>
          {org.industry && (
            <div className="mt-3 flex items-center gap-1.5 rounded-lg bg-white/10 px-2.5 py-1.5 text-[11px] text-blue-100">
              <Building2 className="h-3.5 w-3.5 shrink-0 text-amber-300" />
              <span className="truncate">{org.industry}</span>
            </div>
          )}
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {navItems.map((item) => {
            const Icon = item.icon
            const isActive = !selectedMeetingId && activeTab === item.id
            return (
              <button
                key={item.id}
                onClick={() => {
                  setSelectedMeetingId(null)
                  setActiveTab(item.id)
                }}
                className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-sm font-medium transition ${
                  isActive
                    ? 'bg-bsr-blue text-white shadow'
                    : 'text-blue-100/80 hover:bg-white/10 hover:text-white'
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            )
          })}
        </nav>

        <div className="m-3 rounded-xl border border-white/10 bg-white/5 p-3.5 text-xs">
          <div className="flex items-center gap-1.5 font-semibold text-emerald-300">
            <ShieldCheck className="h-4 w-4" /> Bảo mật Doanh nghiệp
          </div>
          <p className="mt-1 text-[11px] text-blue-200/80">
            Chế độ AI:{' '}
            <strong className="text-white">{aiHealth?.execution_mode || 'hybrid_local_first'}</strong>
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto p-5 md:p-7">
        {selectedMeetingId ? (
          <MeetingDetail
            meetingId={selectedMeetingId}
            onBack={() => {
              setSelectedMeetingId(null)
              refreshAll()
            }}
          />
        ) : activeTab === 'dashboard' ? (
          <Dashboard
            meetings={meetings}
            dictionaries={dictionaries}
            aiHealth={aiHealth}
            onSelectMeeting={(id) => setSelectedMeetingId(id)}
            onRefresh={refreshAll}
          />
        ) : activeTab === 'record' ? (
          <LiveRecord
            dictionaries={dictionaries}
            organization={org}
            onMeetingCreated={async (id) => {
              await refreshAll()
              setSelectedMeetingId(id)
            }}
          />
        ) : activeTab === 'dictionary' ? (
          <DictionaryAndVoiceprint
            dictionaries={dictionaries}
            voiceprints={voiceprints}
            onRefresh={refreshAll}
          />
        ) : (
          <AISettings aiHealth={aiHealth} onRefresh={refreshAll} />
        )}
      </main>
    </div>
  )
}
