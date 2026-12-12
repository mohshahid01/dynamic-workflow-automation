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

  function getAnalytics() {
    const completionTimes = responses
      .map(response => response.completion_time_seconds)
      .filter(value =>
        typeof value === 'number' &&
        Number.isFinite(value) &&
        value >= 0
      )

    const averageCompletion = completionTimes.length
      ? Math.round(
          completionTimes.reduce((sum, value) => sum + value, 0) /
          completionTimes.length
        )
      : null

    const latestSubmission = responses.reduce((latest, response) => {
      const current = new Date(response.submitted_at)

      if (Number.isNaN(current.getTime())) return latest

      return !latest || current > latest ? current : latest
    }, null)

    function dateKey(date) {
      return [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, '0'),
        String(date.getDate()).padStart(2, '0'),
      ].join('-')
    }

    const today = new Date()
    today.setHours(0, 0, 0, 0)

    const activity = Array.from({ length: 7 }, (_, index) => {
      const date = new Date(today)
      date.setDate(today.getDate() - (6 - index))

      const key = dateKey(date)

      const count = responses.filter(response => {
        const submitted = new Date(response.submitted_at)

        return (
          !Number.isNaN(submitted.getTime()) &&
          dateKey(submitted) === key
        )
      }).length

      return {
        label: date.toLocaleDateString(undefined, { weekday: 'short' }),
        date: key,
        count,
      }
    })

    const maxActivity = Math.max(
      1,
      ...activity.map(day => day.count)
    )

    return {
      total: responses.length,
      averageCompletion,
      latestSubmission,
      completionRecorded: completionTimes.length,
      activity,
      maxActivity,
    }
  }

  const analytics = getAnalytics()

  function exportCSV() {
    if (!responses.length) return

    const fieldMap = new Map()

    responses.forEach(response => {
      response.answers.forEach(answer => {
        if (!fieldMap.has(answer.field_id)) {
          fieldMap.set(answer.field_id, answer.field_label)
        }
      })
    })

    const fields = Array.from(fieldMap.entries())

    const headers = [
      'Response ID',
      'Submitted At',
      'Completion Time (seconds)',
      ...fields.map(([, label]) => label),
    ]

    function escapeCSV(value) {
      let text = ''

      if (value === null || value === undefined) {
        text = ''
      } else if (Array.isArray(value)) {
        text = value.join(', ')
      } else if (typeof value === 'object') {
        text = JSON.stringify(value)
      } else {
        text = String(value)
      }

      return '"' + text.replace(/"/g, '""') + '"'
    }

    const rows = responses.map(response => {
      const answerMap = new Map(
        response.answers.map(answer => [
          answer.field_id,
          answer.value,
        ])
      )

      return [
        response.response_id,
        response.submitted_at,
        response.completion_time_seconds ?? '',
        ...fields.map(([fieldId]) => answerMap.get(fieldId) ?? ''),
      ]
    })

    const csv = [
      headers,
      ...rows,
    ].map(row => row.map(escapeCSV).join(',')).join('\r\n')

    const blob = new Blob(
      ['\uFEFF' + csv],
      { type: 'text/csv;charset=utf-8;' }
    )

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')

    link.href = url
    link.download = `form-responses-${formId}-${new Date()
      .toISOString()
      .slice(0, 10)}.csv`

    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)

    URL.revokeObjectURL(url)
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
        <div className="response-header-actions">
          <button
            type="button"
            className="primary-btn"
            onClick={exportCSV}
            disabled={loading || responses.length === 0}
          >
            ↓ Export CSV
          </button>
          <span className="status published">Responses</span>
        </div>
      </div>

      {!loading && !error && responses.length > 0 && (
        <section className="response-analytics">
          <div className="analytics-stats">
            <article className="analytics-card">
              <span>Total submissions</span>
              <strong>{analytics.total}</strong>
            </article>

            <article className="analytics-card">
              <span>Average completion time</span>
              <strong>
                {analytics.averageCompletion === null
                  ? 'N/A'
                  : `${analytics.averageCompletion}s`}
              </strong>
              <small>
                Based on {analytics.completionRecorded} recorded responses
              </small>
            </article>

            <article className="analytics-card">
              <span>Latest submission</span>
              <strong className="analytics-date">
                {analytics.latestSubmission
                  ? analytics.latestSubmission.toLocaleDateString()
                  : 'N/A'}
              </strong>
            </article>
          </div>

          <div className="activity-panel">
            <div className="section-heading">
              <div>
                <h3>Submission activity</h3>
                <span>Last seven days</span>
              </div>
              <strong>
                {analytics.activity.reduce(
                  (sum, day) => sum + day.count,
                  0
                )} submissions
              </strong>
            </div>

            <div className="activity-chart">
              {analytics.activity.map(day => (
                <div className="activity-column" key={day.date}>
                  <strong>{day.count}</strong>
                  <div className="activity-bar-area">
                    <div
                      className="activity-bar"
                      style={{
                        height: `${Math.max(
                          6,
                          (day.count / analytics.maxActivity) * 100
                        )}%`,
                      }}
                      title={`${day.date}: ${day.count} submissions`}
                    />
                  </div>
                  <span>{day.label}</span>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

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
