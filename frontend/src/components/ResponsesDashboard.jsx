import { useEffect, useState } from 'react'

export default function ResponsesDashboard({ formId, token }) {
  const [responses, setResponses] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false

    async function loadResponses() {
      setLoading(true)
      setError('')

      try {
        const result = await fetch(
          `/api/forms/${formId}/submissions`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          },
        )

        const data = await result.json().catch(() => [])

        if (!result.ok) {
          throw new Error(data?.detail || 'Unable to load responses')
        }

        if (!cancelled) {
          setResponses(data)
          setSelected(data[0] || null)
        }
      } catch (err) {
        if (!cancelled) setError(err.message)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    loadResponses()

    return () => {
      cancelled = true
    }
  }, [formId, token])

  function formatDate(value) {
    return new Date(value).toLocaleString()
  }

  function formatValue(value) {
    if (value === null || value === undefined || value === '') {
      return '—'
    }

    if (Array.isArray(value)) return value.join(', ')
    if (typeof value === 'object') return JSON.stringify(value)

    return String(value)
  }

  return (
    <section className="panel responses-panel">
      <div className="section-heading">
        <div>
          <h2>Form Responses</h2>
          <span>{responses.length} submissions received</span>
        </div>
        <span className="status published">Responses</span>
      </div>

      {loading && (
        <p className="empty-state">Loading responses...</p>
      )}

      {error && (
        <div className="alert error">{error}</div>
      )}

      {!loading && !error && responses.length === 0 && (
        <div className="empty-state">
          <div className="empty-icon">▤</div>
          <h3>No responses yet</h3>
          <p>Responses will appear here after someone submits your public form.</p>
        </div>
      )}

      {!loading && !error && responses.length > 0 && (
        <div className="responses-layout">
          <div className="response-list">
            {responses.map((response, index) => (
              <button
                type="button"
                key={response.response_id}
                className={`response-item ${
                  selected?.response_id === response.response_id
                    ? 'active'
                    : ''
                }`}
                onClick={() => setSelected(response)}
              >
                <strong>Response #{responses.length - index}</strong>
                <span>{formatDate(response.submitted_at)}</span>
                <small>
                  {response.answers.length} answers
                </small>
              </button>
            ))}
          </div>

          <div className="response-details">
            {selected && (
              <>
                <h3>Response Details</h3>

                <div className="response-meta">
                  <p>
                    <strong>Submitted:</strong>{' '}
                    {formatDate(selected.submitted_at)}
                  </p>
                  <p>
                    <strong>Completion time:</strong>{' '}
                    {selected.completion_time_seconds == null
                      ? 'Not recorded'
                      : `${selected.completion_time_seconds} seconds`}
                  </p>
                  <p className="response-id">
                    <strong>Response ID:</strong>{' '}
                    {selected.response_id}
                  </p>
                </div>

                <h3>Submitted Answers</h3>

                {selected.answers.map(answer => (
                  <div className="answer-card" key={answer.field_id}>
                    <strong>{answer.field_label}</strong>
                    <p>{formatValue(answer.value)}</p>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}
