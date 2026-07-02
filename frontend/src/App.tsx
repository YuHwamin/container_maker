import { useEffect, useState } from 'react'
import './App.css'

const API_BASE = 'http://localhost:8000'
const IMAGE_OPTIONS = ['nginx', 'ubuntu', 'python', 'redis', 'alpine'] as const

interface ContainerInfo {
  id: string
  name: string
  image: string
  status: string
  cpu: number
  memory_mb: number
}

function formatMemory(mb: number) {
  return mb >= 1024 ? `${(mb / 1024).toFixed(mb % 1024 === 0 ? 0 : 1)}GB` : `${mb}MB`
}

function App() {
  const [image, setImage] = useState<string>(IMAGE_OPTIONS[0])
  const [cpuCores, setCpuCores] = useState(1)
  const [memoryMb, setMemoryMb] = useState(512)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [containers, setContainers] = useState<ContainerInfo[]>([])
  const [busyId, setBusyId] = useState<string | null>(null)

  const fetchContainers = async () => {
    const res = await fetch(`${API_BASE}/containers`)
    if (!res.ok) return
    setContainers(await res.json())
  }

  useEffect(() => {
    fetchContainers()
    const intervalId = setInterval(fetchContainers, 8000)
    return () => clearInterval(intervalId)
  }, [])

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault()
    setCreating(true)
    setError(null)
    try {
      const res = await fetch(`${API_BASE}/containers`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image, cpu: cpuCores, memory_mb: memoryMb }),
      })
      if (!res.ok) {
        const body = await res.json()
        throw new Error(body.detail ?? '컨테이너 생성에 실패했습니다')
      }
      await fetchContainers()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setCreating(false)
    }
  }

  const handleStop = async (id: string) => {
    setBusyId(id)
    await fetch(`${API_BASE}/containers/${id}/stop`, { method: 'POST' })
    await fetchContainers()
    setBusyId(null)
  }

  const handleDelete = async (id: string) => {
    setBusyId(id)
    await fetch(`${API_BASE}/containers/${id}`, { method: 'DELETE' })
    await fetchContainers()
    setBusyId(null)
  }

  const handleResume = async (id: string) => {
    setBusyId(id)
    await fetch(`${API_BASE}/containers/${id}/resume`, { method: 'POST' })
    await fetchContainers()
    setBusyId(null)
  }

  return (
    <section id="form-page">
      <div className="card">
        <header>
          <h1>컨테이너 생성</h1>
          <p className="subtitle">이미지와 리소스를 선택하세요</p>
        </header>

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="image">이미지</label>
            <select id="image" value={image} onChange={(e) => setImage(e.target.value)}>
              {IMAGE_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <div className="field-header">
              <label htmlFor="cpu">CPU</label>
              <span className="value-badge">{cpuCores} 코어</span>
            </div>
            <input
              id="cpu"
              type="range"
              min={0.5}
              max={2}
              step={0.5}
              value={cpuCores}
              onChange={(e) => setCpuCores(Number(e.target.value))}
            />
            <div className="range-scale">
              <span>0.5</span>
              <span>2</span>
            </div>
          </div>

          <div className="field">
            <div className="field-header">
              <label htmlFor="memory">메모리</label>
              <span className="value-badge">{formatMemory(memoryMb)}</span>
            </div>
            <input
              id="memory"
              type="range"
              min={128}
              max={2048}
              step={128}
              value={memoryMb}
              onChange={(e) => setMemoryMb(Number(e.target.value))}
            />
            <div className="range-scale">
              <span>128MB</span>
              <span>2GB</span>
            </div>
          </div>

          <button type="submit" disabled={creating}>
            {creating ? '생성 중...' : '컨테이너 생성'}
          </button>
        </form>

        {error && <p className="error">{error}</p>}
      </div>

      <div className="card">
        <header>
          <h1 className="list-title">내 컨테이너</h1>
        </header>

        {containers.length === 0 ? (
          <p className="empty">아직 생성된 컨테이너가 없습니다</p>
        ) : (
          <ul className="container-list">
            {containers.map((c) => (
              <li key={c.id}>
                <div className="container-info">
                  <span className="container-name">{c.name}</span>
                  <span className={`status status-${c.status}`}>{c.status}</span>
                </div>
                <div className="container-meta">
                  {c.image} · {c.cpu} 코어 · {formatMemory(c.memory_mb)}
                </div>
                <div className="container-actions">
                  {c.status === 'pending' ? (
                    <button
                      type="button"
                      disabled={busyId === c.id}
                      onClick={() => handleResume(c.id)}
                    >
                      재개
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={busyId === c.id || c.status !== 'running'}
                      onClick={() => handleStop(c.id)}
                    >
                      중지
                    </button>
                  )}
                  <button
                    type="button"
                    className="danger"
                    disabled={busyId === c.id}
                    onClick={() => handleDelete(c.id)}
                  >
                    삭제
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}

export default App
