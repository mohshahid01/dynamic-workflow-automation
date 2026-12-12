import { useEffect, useState } from 'react'

const API = '/api'

function isEmptyValue(value) {
  return (
    value === null ||
    value === undefined ||
    (typeof value === 'string' && value.trim() === '') ||
    (Array.isArray(value) && value.length === 0)
  )
}

function matchesRule(rule, answers) {
  const value = answers[rule.trigger_field_id]
  const comparison = rule.comparison_value ?? ''

  if (rule.operator === 'is_empty') {
    return isEmptyValue(value)
  }

  // Match backend behavior: other operators do not match empty values.
  if (isEmptyValue(value)) {
    return false
  }

  switch (rule.operator) {
    case 'equals':
      return String(value) === String(comparison)

    case 'not_equals':
      return String(value) !== String(comparison)

    case 'contains':
      if (Array.isArray(value)) {
        return value.includes(comparison)
      }

      return String(value).includes(String(comparison))

    case 'greater_than': {
      const actual = Number(value)
      const expected = Number(comparison)

      return (
        Number.isFinite(actual) &&
        Number.isFinite(expected) &&
        actual > expected
      )
    }

    case 'less_than': {
      const actual = Number(value)
      const expected = Number(comparison)

      return (
        Number.isFinite(actual) &&
        Number.isFinite(expected) &&
        actual < expected
      )
    }

    default:
      return false
  }
}

function calculateFieldStates(fields, rules, answers) {
  const states = {}

  for (const field of fields) {
    const fieldId = String(field.id)

    states[fieldId] = {
      visible: true,
      enabled: true,
      required: false,
    }

    const targetRules = rules.filter(
      rule => String(rule.target_field_id) === fieldId,
    )

    const matchingRules = targetRules.filter(
      rule => matchesRule(rule, answers),
    )

    const showRules = targetRules.filter(rule => rule.action === 'show')
    const hideRules = matchingRules.filter(rule => rule.action === 'hide')
    const enableRules = targetRules.filter(rule => rule.action === 'enable')
    const disableRules = matchingRules.filter(
      rule => rule.action === 'disable',
    )
    const requireRules = matchingRules.filter(
      rule => rule.action === 'require',
    )

    if (showRules.length > 0) {
      states[fieldId].visible = showRules.some(rule =>
        matchingRules.includes(rule),
      )
    }

    if (hideRules.length > 0) {
      states[fieldId].visible = false
    }

    if (enableRules.length > 0) {
      states[fieldId].enabled = enableRules.some(rule =>
        matchingRules.includes(rule),
      )
    }

    if (disableRules.length > 0) {
      states[fieldId].enabled = false
    }

    if (requireRules.length > 0) {
      states[fieldId].required = true
    }
  }

  return states
}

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

  const fields = form?.fields || []
  const rules = form?.rules || []

  // Re-evaluated whenever answers or the loaded form changes.
  const fieldStates = calculateFieldStates(fields, rules, answers)

  async function submitForm(event) {
    event.preventDefault()
    setSubmitting(true)
    setError('')

    try {
      // Only submit fields that are currently visible and enabled.
      const filteredAnswers = {}

      for (const field of fields) {
        const fieldId = String(field.id)
        const state = fieldStates[fieldId]

        if (state?.visible && state?.enabled) {
          if (Object.prototype.hasOwnProperty.call(answers, fieldId)) {
            filteredAnswers[fieldId] = answers[fieldId]
          }
        }
      }

      const response = await fetch(
        `${API}/public/forms/${slug}/submissions`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ answers: filteredAnswers }),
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

  function renderField(field, state) {
    const fieldId = String(field.id)
    const value = answers[fieldId]
    const required = (field.is_required || state.required) && state.enabled
    const disabled = !state.enabled

    const common = {
      id: fieldId,
      required,
      disabled,
      placeholder: field.placeholder || '',
      value: value ?? '',
      onChange: event => updateAnswer(fieldId, event.target.value),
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
                  name={fieldId}
                  value={option.option_value}
                  required={required && !value}
                  disabled={disabled}
                  checked={value === option.option_value}
                  onChange={() => updateAnswer(fieldId, option.option_value)}
                />
                {option.option_label}
              </label>
            ))}
          </div>
        )

      case 'checkbox': {
        const selected = Array.isArray(value) ? value : []

        return (
          <div className="public-choice-list">
            {field.options.map((option, index) => (
              <label key={option.id} className="public-choice">
                <input
                  type="checkbox"
                  checked={selected.includes(option.option_value)}
                  disabled={disabled}
                  onChange={event => {
                    const next = event.target.checked
                      ? [...selected, option.option_value]
                      : selected.filter(item => item !== option.option_value)

                    updateAnswer(fieldId, next)
                  }}
                />
                {option.option_label}
              </label>
            ))}
          </div>
        )
      }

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
          {fields.map(field => {
            const state = fieldStates[String(field.id)]

            if (!state?.visible) {
              return null
            }

            const required = field.is_required || state.required

            return (
              <div className="public-field" key={field.id}>
                <label htmlFor={field.id}>
                  {field.label}
                  {required && state.enabled && (
                    <span className="required-star"> *</span>
                  )}
                </label>

                {renderField(field, state)}
              </div>
            )
          })}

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
