import React, { useEffect, useRef, useState } from 'react'
import WaveSurfer from 'wavesurfer.js'
import { Pause, Play, RotateCcw, Volume2 } from 'lucide-react'
import { formatDuration } from '../utils/format'

export default function AudioPlayer({ audioUrl, seekRequest, onTimeUpdate }) {
  const containerRef = useRef(null)
  const wsRef = useRef(null)
  const [isPlaying, setIsPlaying] = useState(false)
  const [ready, setReady] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const [rate, setRate] = useState(1)

  useEffect(() => {
    if (!containerRef.current || !audioUrl) return

    const ws = WaveSurfer.create({
      container: containerRef.current,
      waveColor: '#94a3b8',
      progressColor: '#164E8A',
      cursorColor: '#D97706',
      barWidth: 2,
      barGap: 2,
      barRadius: 2,
      height: 68,
      normalize: true,
    })

    ws.load(audioUrl)
    ws.on('ready', () => {
      setReady(true)
      setDuration(ws.getDuration())
    })
    ws.on('play', () => setIsPlaying(true))
    ws.on('pause', () => setIsPlaying(false))
    ws.on('finish', () => setIsPlaying(false))
    ws.on('audioprocess', () => {
      const t = ws.getCurrentTime()
      setCurrentTime(t)
      onTimeUpdate?.(t)
    })
    ws.on('interaction', () => {
      const t = ws.getCurrentTime()
      setCurrentTime(t)
      onTimeUpdate?.(t)
    })

    wsRef.current = ws
    return () => {
      ws.destroy()
      wsRef.current = null
      setReady(false)
    }
  }, [audioUrl])

  useEffect(() => {
    if (seekRequest && wsRef.current && ready) {
      const target = Math.max(0, Math.min(seekRequest.time, duration || 99999))
      wsRef.current.setTime(target)
      wsRef.current.play()
    }
  }, [seekRequest, ready, duration])

  const togglePlay = () => {
    if (wsRef.current && ready) wsRef.current.playPause()
  }

  const handleRateChange = (nextRate) => {
    setRate(nextRate)
    if (wsRef.current) wsRef.current.setPlaybackRate(nextRate)
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={togglePlay}
            disabled={!ready}
            className="flex h-10 w-10 items-center justify-center rounded-full bg-bsr-navy text-white transition hover:bg-bsr-blue disabled:opacity-50"
            title={isPlaying ? 'Tạm dừng' : 'Phát âm thanh'}
          >
            {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5 translate-x-0.5" />}
          </button>
          <button
            onClick={() => {
              if (wsRef.current) {
                wsRef.current.setTime(0)
                setCurrentTime(0)
              }
            }}
            className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
            title="Phát lại từ đầu"
          >
            <RotateCcw className="h-4 w-4" />
          </button>
          <div className="text-sm font-medium text-slate-700">
            <span className="font-mono text-bsr-navy">{formatDuration(currentTime)}</span>
            <span className="mx-1.5 text-slate-400">/</span>
            <span className="font-mono text-slate-500">{formatDuration(duration)}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Volume2 className="h-4 w-4 text-slate-400" />
          <span className="text-xs text-slate-500">Tốc độ:</span>
          {[0.75, 1, 1.25, 1.5].map((r) => (
            <button
              key={r}
              onClick={() => handleRateChange(r)}
              className={`rounded-md px-2 py-1 text-xs font-semibold transition ${
                rate === r ? 'bg-bsr-navy text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {r}x
            </button>
          ))}
        </div>
      </div>

      <div ref={containerRef} className="w-full cursor-pointer rounded-lg bg-slate-50/80 px-2 py-1" />
      <p className="mt-2 text-xs text-slate-500">
        Mẹo: Nhấp trực tiếp vào bất kỳ câu hội thoại nào bên dưới (Click-to-Seek) để nhảy đến đúng giây phát biểu.
      </p>
    </div>
  )
}
