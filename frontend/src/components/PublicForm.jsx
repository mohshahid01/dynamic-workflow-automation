import { useEffect, useState } from 'react'

const API = '/api'

export default function PublicForm({ slug }) {
  const [form, setForm] = useState(null)
  const [answers, setAnswers] = useState({})
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [submitted, setSubmitted] = useState(false)

  useEffect(() => {
    async function loadForm() {
      try {
        const response = await fetch(`${API}/public/forms/${slug}`)
        const data = await response.json()

        if (!response.ok) {
          throw new Error(data.detail || 'Unable to load this form.')
        }

        setForm(data)
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadForm()
  }, [slug])

  function updateAnswer(fieldId, value) {
    setAnswers(current => ({
      ...current,
      [fieldId]: value,
    }))
  }

  async function submitForm(event) {
    event.preventDefault()
    setSubmitting(true)
    setError('')

    try {
      const response = await fetch(
        `${API}/public/forms/${slug}/submissions`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ answers }),
        },
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Submission failed.')
      }

      setSubmitted(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return <main className="public-page"><p>Loading form...</p></main>
  }

  if (error && !form) {
    return (
      <main className="public-page">
        <section className="public-card">
          <h1>Form unavailable</h1>
          <p>{error}</p>
        </section>
      </main>
    )
  }

  if (submitted) {
    return (
      <main className="public-page">
        <section className="public-card success-card">
          <div className="public-success-icon">✓</div>
          <h1>Response submitted</h1>
          <p>Your response has been received successfully.</p>
        </section>
      </main>
    )
  }

  function renderField(field) {
    const value = answers[field.id]
    const common = {
      id: field.id,
      required: field.is_required,
      placeholder: field.placeholder || '',
      value: value ?? '',
      onChange: event => updateAnswer(field.id, event.target.value),
    }

    switch (field.field_type) {
      case 'textarea':
        return <textarea {...common} />

      case 'email':
        return <input {...common} type="email" />

      case 'url':
        return <input {...common} type="url" />

      case 'phone':
        return <input {...common} type="tel" />

      case 'number':
        return (
          <input
            {...common}
            type="number"
            min={field.validation_config?.minimum}
            max={field.validation_config?.maximum}
          />
        )

      case 'date':
        return (
          <input
            {...common}
            type="date"
            min={field.validation_config?.minimum}
            max={field.validation_config?.maximum}
          />
        )

      case 'select':
        return (
          <select {...common}>
            <option value="">Select an option</option>
            {field.options.map(option => (
              <option key={option.id} value={option.option_value}>
                {option.option_label}
              </option>
            ))}
          </select>
        )

      case 'radio':
        return (
          <div className="public-choice-list">
            {field.options.map(option => (
              <label key={option.id} className="public-choice">
                <input
                  type="radio"
                  name={field.id}
                  value={option.option_value}
                  required={field.is_required && !value}
                  checked={value === option.option_value}
                  onChange={() => updateAnswer(field.id, option.option_value)}
                />
                {option.option_label}
              </label>
            ))}
          </div>
        )

      case 'checkbox':
        return (
          <div className="public-choice-list">
            {field.options.map(option => {
              const selected = Array.isArray(value) ? value : []

              return (
                <label key={option.id} className="public-choice">
                  <input
                    type="checkbox"
                    checked={selected.includes(option.option_value)}
                    onChange={event => {
                      const next = event.target.checked
                        ? [...selected, option.option_value]
                        : selected.filter(item => item !== option.option_value)

                      updateAnswer(field.id, next)
                    }}
                  />
                  {option.option_label}
                </label>
              )
            })}
          </div>
        )

      default:
        return <input {...common} type="text" />
    }
  }

  return (
    <main className="public-page">
      <section className="public-card">
        <div className="brand-mark">DW</div>
        <p className="eyebrow">PUBLIC FORM · VERSION {form.version_number}</p>
        <h1>{form.title}</h1>

        {form.description && (
          <p className="public-description">{form.description}</p>
        )}

        {error && <div className="alert error">{error}</div>}

        <form onSubmit={submitForm}>
          {form.fields.map(field => (
            <div className="public-field" key={field.id}>
              <label htmlFor={field.id}>
                {field.label}
                {field.is_required && <span className="required-star"> *</span>}
              </label>
              {renderField(field)}
            </div>
          ))}

          <button
            className="primary-btn full-btn"
            disabled={submitting}
          >
            {submitting ? 'Submitting...' : 'Submit response'}
          </button>
        </form>

        <p className="public-footer">Powered by Workflow Studio</p>
      </section>
    </main>
  )
}
