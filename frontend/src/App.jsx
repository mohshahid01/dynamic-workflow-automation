import PublicForm from './components/PublicForm'
import ResponsesDashboard from './components/ResponsesDashboard'
import { useEffect, useState } from 'react'
import './App.css'

const API = '/api'

const FIELD_TYPES = [
  'text', 'textarea', 'email', 'url', 'phone',
  'number', 'date', 'select', 'radio', 'checkbox',
]

const CHOICE_TYPES = ['select', 'radio', 'checkbox']

async function apiRequest(path, options = {}, token = null) {
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  }

  const response = await fetch(`${API}${path}`, {
    ...options,
    headers,
  })

  const data = response.status === 204
    ? null
    : await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(data?.detail || 'Something went wrong')
  }

  return data
}

function App() {
  const [token, setToken] = useState(localStorage.getItem('token'))
  const [user, setUser] = useState(null)
  const [forms, setForms] = useState([])
  const [mode, setMode] = useState('login')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [showCreate, setShowCreate] = useState(false)

  const [selectedForm, setSelectedForm] = useState(null)
  const [selectedResponsesForm, setSelectedResponsesForm] = useState(null)
  const [fields, setFields] = useState([])
  const [rules, setRules] = useState([])
  const [editingRuleId, setEditingRuleId] = useState(null)
  const [savingRule, setSavingRule] = useState(false)
  const [ruleData, setRuleData] = useState({
    trigger_field_id: '',
    operator: 'equals',
    comparison_value: '',
    target_field_id: '',
    action: 'show',
  })
  const [builderLoading, setBuilderLoading] = useState(false)
  const [addingField, setAddingField] = useState(false)
  const [shareLinks, setShareLinks] = useState([])
  const [publishing, setPublishing] = useState(false)
  const [creatingLink, setCreatingLink] = useState(false)

  const [authData, setAuthData] = useState({
    full_name: '',
    email: '',
    password: '',
  })

  const [formData, setFormData] = useState({
    title: '',
    description: '',
  })

  const [fieldData, setFieldData] = useState({
    label: '',
    field_type: 'text',
    placeholder: '',
    is_required: false,
    options: '',
  })

  useEffect(() => {
    if (token) loadDashboard()
  }, [token])

  async function loadDashboard() {
    setLoading(true)
    setError('')

    try {
      const [userData, formList] = await Promise.all([
        apiRequest('/auth/me', {}, token),
        apiRequest('/forms', {}, token),
      ])

      setUser(userData)
      setForms(formList)
    } catch (err) {
      logout()
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleAuth(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setSuccess('')

    try {
      if (mode === 'register') {
        await apiRequest('/auth/signup', {
          method: 'POST',
          body: JSON.stringify(authData),
        })

        setSuccess('Account created. You can now log in.')
        setMode('login')
        setAuthData({
          full_name: '',
          email: authData.email,
          password: '',
        })
      } else {
        const result = await apiRequest('/auth/signin', {
          method: 'POST',
          body: JSON.stringify({
            email: authData.email,
            password: authData.password,
          }),
        })

        localStorage.setItem('token', result.access_token)
        setToken(result.access_token)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function logout() {
    localStorage.removeItem('token')
    setToken(null)
    setUser(null)
    setForms([])
    setSelectedForm(null)
    setFields([])
  }

  async function createForm(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setSuccess('')

    try {
      await apiRequest('/forms', {
        method: 'POST',
        body: JSON.stringify(formData),
      }, token)

      setFormData({ title: '', description: '' })
      setShowCreate(false)
      setSuccess('Form created successfully.')
      await loadDashboard()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function archiveForm(formId) {
    if (!window.confirm('Are you sure you want to archive this form?')) return

    setError('')
    setSuccess('')

    try {
      await apiRequest(`/forms/${formId}/archive`, {
        method: 'PATCH',
      }, token)

      setSuccess('Form archived.')
      await loadDashboard()
    } catch (err) {
      setError(err.message)
    }
  }

  async function openBuilder(form) {
    setSelectedForm(form)
    setFields([])
    setRules([])
    setEditingRuleId(null)
    setError('')
    setSuccess('')
    setBuilderLoading(true)
    
    try {
      const result = await apiRequest(
        `/forms/${form.id}/fields`,
        {},
        token,
      )
      setFields(result)
      const links = await apiRequest(
        `/forms/${form.id}/share-links`,
          {},
           token,
           )

       setShareLinks(links)

       const existingRules = await apiRequest(
         `/forms/${form.id}/rules`,
         {},
         token,
       )
       setRules(existingRules)
    } catch (err) {
      setError(err.message)
    } finally {
      setBuilderLoading(false)
    }
  }

  function closeBuilder() {
    setSelectedForm(null)
    setFields([])
    setRules([])
    setEditingRuleId(null)
    setError('')
    setSuccess('')
    setShareLinks([])
  }
   
  async function publishForm() {
  if (!selectedForm) return

  setPublishing(true)
  setError('')
  setSuccess('')

  try {
    await apiRequest(
      `/forms/${selectedForm.id}/publish`,
      { method: 'POST' },
      token,
    )

    setSuccess('Form published successfully.')

    const links = await apiRequest(
      `/forms/${selectedForm.id}/share-links`,
      {},
      token,
    )

    setShareLinks(links)
    await loadDashboard()
  } catch (err) {
    setError(err.message)
  } finally {
    setPublishing(false)
  }
}

async function createShareLink() {
  if (!selectedForm) return

  setCreatingLink(true)
  setError('')
  setSuccess('')

  try {
    const link = await apiRequest(
      `/forms/${selectedForm.id}/share-links`,
      {
        method: 'POST',
        body: JSON.stringify({}),
      },
      token,
    )

    setShareLinks(previous => [link, ...previous])
    setSuccess('Public share link created.')
  } catch (err) {
    setError(err.message)
  } finally {
    setCreatingLink(false)
  }
}

async function deactivateShareLink(linkId) {
  setError('')
  setSuccess('')

  try {
    await apiRequest(
      `/share-links/${linkId}/deactivate`,
      { method: 'PATCH' },
      token,
    )

    setShareLinks(previous =>
      previous.map(link =>
        link.id === linkId
          ? { ...link, is_active: false }
          : link
      )
    )

    setSuccess('Share link deactivated.')
  } catch (err) {
    setError(err.message)
  }
}

async function copyShareUrl(slug) {
  const url = `${window.location.origin}/public/${slug}`

  try {
    await navigator.clipboard.writeText(url)
    setSuccess('Public URL copied to clipboard.')
  } catch {
    setError('Could not copy URL. Please copy it manually: ' + url)
  }
}

  function resetRuleEditor() {
    setEditingRuleId(null)
    setRuleData({
      trigger_field_id: '',
      operator: 'equals',
      comparison_value: '',
      target_field_id: '',
      action: 'show',
    })
  }

  function editRule(rule) {
    setEditingRuleId(rule.id)
    setRuleData({
      trigger_field_id: rule.trigger_field_id,
      operator: rule.operator,
      comparison_value: rule.comparison_value || '',
      target_field_id: rule.target_field_id,
      action: rule.action,
    })
    setError('')
    setSuccess('')
  }

  async function saveRule(event) {
    event.preventDefault()

    if (!selectedForm) return

    if (!ruleData.trigger_field_id || !ruleData.target_field_id) {
      setError('Select both trigger and target fields.')
      return
    }

    if (ruleData.trigger_field_id === ruleData.target_field_id) {
      setError('Trigger and target fields must be different.')
      return
    }

    if (
      ruleData.operator !== 'is_empty' &&
      !ruleData.comparison_value.trim()
    ) {
      setError('Enter a comparison value for this condition.')
      return
    }

    setSavingRule(true)
    setError('')
    setSuccess('')

    try {
      const payload = {
        ...ruleData,
        comparison_value:
          ruleData.operator === 'is_empty'
            ? ''
            : ruleData.comparison_value.trim(),
      }

      const saved = await apiRequest(
        editingRuleId
          ? `/forms/${selectedForm.id}/rules/${editingRuleId}`
          : `/forms/${selectedForm.id}/rules`,
        {
          method: editingRuleId ? 'PUT' : 'POST',
          body: JSON.stringify(payload),
        },
        token,
      )

      setRules(current =>
        editingRuleId
          ? current.map(rule => rule.id === saved.id ? saved : rule)
          : [...current, saved]
      )

      resetRuleEditor()
      setSuccess(editingRuleId ? 'Conditional rule updated.' : 'Conditional rule created.')
    } catch (err) {
      setError(err.message)
    } finally {
      setSavingRule(false)
    }
  }

  async function removeRule(ruleId) {
    if (!window.confirm('Delete this conditional rule?')) return

    setError('')
    setSuccess('')

    try {
      await apiRequest(
        `/forms/${selectedForm.id}/rules/${ruleId}`,
        { method: 'DELETE' },
        token,
      )

      setRules(current => current.filter(rule => rule.id !== ruleId))

      if (editingRuleId === ruleId) {
        resetRuleEditor()
      }

      setSuccess('Conditional rule deleted.')
    } catch (err) {
      setError(err.message)
    }
  }

  async function addField(event) {
    event.preventDefault()
    if (!selectedForm) return

    setAddingField(true)
    setError('')
    setSuccess('')

    try {
      const options = CHOICE_TYPES.includes(fieldData.field_type)
        ? fieldData.options
            .split('\n')
            .map(value => value.trim())
            .filter(Boolean)
            .map(value => ({
              option_label: value,
              option_value: value.toLowerCase().replace(/\s+/g, '_'),
            }))
        : []

      if (CHOICE_TYPES.includes(fieldData.field_type) && options.length === 0) {
        throw new Error('Add at least one option for this field type.')
      }

      const payload = {
        label: fieldData.label.trim(),
        field_type: fieldData.field_type,
        placeholder: fieldData.placeholder.trim() || null,
        is_required: fieldData.is_required,
        options,
      }

      const created = await apiRequest(
        `/forms/${selectedForm.id}/fields`,
        {
          method: 'POST',
          body: JSON.stringify(payload),
        },
        token,
      )

      setFields(current => [...current, created])
      setFieldData({
        label: '',
        field_type: 'text',
        placeholder: '',
        is_required: false,
        options: '',
      })
      setSuccess('Field added successfully.')
    } catch (err) {
      setError(err.message)
    } finally {
      setAddingField(false)
    }
  }

  async function deleteField(fieldId) {
    if (!window.confirm('Delete this field?')) return

    setError('')
    setSuccess('')

    try {
      await apiRequest(`/fields/${fieldId}`, {
        method: 'DELETE',
      }, token)

      setFields(current => current.filter(field => field.id !== fieldId))
      setSuccess('Field deleted.')
    } catch (err) {
      setError(err.message)
    }
  }

  async function moveField(index, direction) {
    const newIndex = index + direction
    if (newIndex < 0 || newIndex >= fields.length) return

    const reordered = [...fields]
    const [moved] = reordered.splice(index, 1)
    reordered.splice(newIndex, 0, moved)

    setError('')
    setSuccess('')

    try {
      const result = await apiRequest(
        `/forms/${selectedForm.id}/reorder-fields`,
        {
          method: 'PATCH',
          body: JSON.stringify({
            field_ids: reordered.map(field => field.id),
          }),
        },
        token,
      )

      setFields(result)
      setSuccess('Field order updated.')
    } catch (err) {
      setError(err.message)
    }
  }

  function openResponses(form) {
    setSelectedResponsesForm(form)
    setError('')
    setSuccess('')
  }

  const publicPath = window.location.pathname
  const publicMatch = publicPath.match(/^\/public\/([^/]+)\/?$/)

  if (publicMatch) {
    return <PublicForm slug={decodeURIComponent(publicMatch[1])} />
  }

  if (!token) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <div className="brand-mark">DW</div>
          <h1>Workflow Studio</h1>
          <p className="subtitle">Dynamic Workflow Automation System</p>

          <div className="auth-tabs">
            <button
              className={mode === 'login' ? 'active' : ''}
              onClick={() => {
                setMode('login')
                setError('')
              }}
            >
              Login
            </button>
            <button
              className={mode === 'register' ? 'active' : ''}
              onClick={() => {
                setMode('register')
                setError('')
              }}
            >
              Register
            </button>
          </div>

          {error && <div className="alert error">{error}</div>}
          {success && <div className="alert success">{success}</div>}

          <form onSubmit={handleAuth}>
            {mode === 'register' && (
              <label>
                Full name
                <input
                  required
                  minLength="2"
                  value={authData.full_name}
                  onChange={e => setAuthData({
                    ...authData,
                    full_name: e.target.value,
                  })}
                  placeholder="Your full name"
                />
              </label>
            )}

            <label>
              Email address
              <input
                type="email"
                required
                value={authData.email}
                onChange={e => setAuthData({
                  ...authData,
                  email: e.target.value,
                })}
                placeholder="you@example.com"
              />
            </label>

            <label>
              Password
              <input
                type="password"
                required
                minLength={mode === 'register' ? 8 : 1}
                value={authData.password}
                onChange={e => setAuthData({
                  ...authData,
                  password: e.target.value,
                })}
                placeholder="Enter your password"
              />
            </label>

            <button className="primary-btn full-btn" disabled={loading}>
              {loading
                ? 'Please wait...'
                : mode === 'login'
                  ? 'Sign in'
                  : 'Create account'}
            </button>
          </form>

          <p className="auth-footer">
            Secure authentication powered by FastAPI
          </p>
        </section>
      </main>
    )
  }

  return (
    <main className="dashboard">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark small">DW</div>
          <span>Workflow Studio</span>
        </div>

        <div className="user-menu">
          <span>{user?.full_name || 'Loading...'}</span>
          <button className="logout-btn" onClick={logout}>Logout</button>
        </div>
      </header>

      <section className="content">
        {selectedResponsesForm ? (
          <>
            <div className="welcome-row">
              <div>
                <p className="eyebrow">FORM RESPONSES</p>
                <h1>{selectedResponsesForm.title}</h1>
                <p className="subtitle">
                  Review submitted answers for this form.
                </p>
              </div>

              <button
                className="secondary-btn"
                onClick={() => setSelectedResponsesForm(null)}
              >
                ← Back to dashboard
              </button>
            </div>

            <ResponsesDashboard
              formId={selectedResponsesForm.id}
              token={token}
            />
          </>
        ) : selectedForm ? (
          <>
            <div className="welcome-row">
              <div>
                <p className="eyebrow">FORM BUILDER</p>
                <h1>{selectedForm.title}</h1>
                <p className="subtitle">
                  Add and manage the fields in this form.
                </p>
              </div>

              <button className="secondary-btn" onClick={closeBuilder}>
                ← Back to dashboard
              </button>
            </div>

            {error && <div className="alert error">{error}</div>}
            {success && <div className="alert success">{success}</div>}

            <section className="panel share-panel">
  <h2>Publish & Share</h2>

  <p className="field-hint">
    Publish your form before generating a public link.
  </p>

  <div className="field-actions">
    <button
      className="primary-btn"
      type="button"
      onClick={publishForm}
      disabled={publishing}
    >
      {publishing ? 'Publishing...' : 'Publish Form'}
    </button>

    <button
      className="secondary-btn"
      type="button"
      onClick={createShareLink}
      disabled={creatingLink}
    >
      {creatingLink ? 'Generating...' : 'Generate Share Link'}
    </button>
  </div>

  <h3>Existing Share Links</h3>

  {shareLinks.length === 0 && (
    <p className="empty-state">No share links generated yet.</p>
  )}

  {shareLinks.map(link => (
    <div className="field-card" key={link.id}>
      <div className="field-card-info">
        <strong>
          {link.is_active ? 'Active link' : 'Inactive link'}
        </strong>

        <span>
          /public/{link.slug}
        </span>
      </div>

      <div className="field-actions">
        {link.is_active && (
          <>
            <button
              type="button"
              onClick={() => copyShareUrl(link.slug)}
            >
              Copy URL
            </button>

            <button
              type="button"
              className="delete-field"
              onClick={() => deactivateShareLink(link.id)}
            >
              Deactivate
            </button>
          </>
        )}
      </div>
    </div>
  ))}
</section>

            <section className="panel rule-panel">
              <div className="section-heading">
                <div>
                  <h2>Conditional Logic</h2>
                  <span className="field-hint">
                    Control field visibility, availability and requirements.
                  </span>
                </div>
                <strong>{rules.length} rule{rules.length === 1 ? '' : 's'}</strong>
              </div>

              {fields.length < 2 ? (
                <p className="empty-state">
                  Add at least two fields before creating conditional rules.
                </p>
              ) : (
                <form onSubmit={saveRule} className="rule-form">
                  <label>
                    When this field changes
                    <select
                      required
                      value={ruleData.trigger_field_id}
                      onChange={e => setRuleData({
                        ...ruleData,
                        trigger_field_id: e.target.value,
                      })}
                    >
                      <option value="">Select trigger field</option>
                      {fields.map(field => (
                        <option key={field.id} value={field.id}>
                          {field.label}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Condition
                    <select
                      value={ruleData.operator}
                      onChange={e => setRuleData({
                        ...ruleData,
                        operator: e.target.value,
                        comparison_value: e.target.value === 'is_empty'
                          ? ''
                          : ruleData.comparison_value,
                      })}
                    >
                      <option value="equals">Equals</option>
                      <option value="not_equals">Does not equal</option>
                      <option value="contains">Contains</option>
                      <option value="greater_than">Greater than</option>
                      <option value="less_than">Less than</option>
                      <option value="is_empty">Is empty</option>
                    </select>
                  </label>

                  {ruleData.operator !== 'is_empty' && (
                    <label>
                      Comparison value
                      <input
                        required
                        maxLength={1000}
                        value={ruleData.comparison_value}
                        onChange={e => setRuleData({
                          ...ruleData,
                          comparison_value: e.target.value,
                        })}
                        placeholder={
                          ruleData.operator === 'greater_than' ||
                          ruleData.operator === 'less_than'
                            ? 'Enter a number'
                            : 'Enter comparison value'
                        }
                        type={
                          ruleData.operator === 'greater_than' ||
                          ruleData.operator === 'less_than'
                            ? 'number'
                            : 'text'
                        }
                        step="any"
                      />
                    </label>
                  )}

                  <label>
                    Apply action to
                    <select
                      required
                      value={ruleData.target_field_id}
                      onChange={e => setRuleData({
                        ...ruleData,
                        target_field_id: e.target.value,
                      })}
                    >
                      <option value="">Select target field</option>
                      {fields
                        .filter(field => field.id !== ruleData.trigger_field_id)
                        .map(field => (
                          <option key={field.id} value={field.id}>
                            {field.label}
                          </option>
                        ))}
                    </select>
                  </label>

                  <label>
                    Action
                    <select
                      value={ruleData.action}
                      onChange={e => setRuleData({
                        ...ruleData,
                        action: e.target.value,
                      })}
                    >
                      <option value="show">Show field</option>
                      <option value="hide">Hide field</option>
                      <option value="enable">Enable field</option>
                      <option value="disable">Disable field</option>
                      <option value="require">Make field required</option>
                    </select>
                  </label>

                  <div className="form-actions">
                    {editingRuleId && (
                      <button
                        type="button"
                        className="secondary-btn"
                        onClick={resetRuleEditor}
                      >
                        Cancel edit
                      </button>
                    )}

                    <button
                      className="primary-btn"
                      disabled={savingRule}
                    >
                      {savingRule
                        ? 'Saving...'
                        : editingRuleId
                          ? 'Update rule'
                          : 'Add rule'}
                    </button>
                  </div>
                </form>
              )}

              <h3>Existing rules</h3>

              {rules.length === 0 ? (
                <p className="empty-state">No conditional rules created yet.</p>
              ) : (
                rules.map(rule => {
                  const trigger = fields.find(
                    field => field.id === rule.trigger_field_id
                  )
                  const target = fields.find(
                    field => field.id === rule.target_field_id
                  )

                  return (
                    <article className="field-card" key={rule.id}>
                      <div className="field-card-info">
                        <strong>
                          {trigger?.label || 'Unknown field'}
                          {' → '}
                          {target?.label || 'Unknown field'}
                        </strong>
                        <span>
                          {rule.operator.replaceAll('_', ' ')}
                          {rule.operator !== 'is_empty'
                            ? ` "${rule.comparison_value}"`
                            : ''}
                          {' · '}
                          {rule.action.replaceAll('_', ' ')}
                        </span>
                      </div>

                      <div className="field-actions">
                        <button
                          type="button"
                          onClick={() => editRule(rule)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="delete-field"
                          onClick={() => removeRule(rule.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </article>
                  )
                })
              )}
            </section>

            <div className="builder-layout">
              <section className="panel builder-panel">
                <h2>Add a field</h2>

                <form onSubmit={addField}>
                  <label>
                    Field label
                    <input
                      required
                      minLength="1"
                      maxLength="255"
                      value={fieldData.label}
                      onChange={e => setFieldData({
                        ...fieldData,
                        label: e.target.value,
                      })}
                      placeholder="e.g. Candidate full name"
                    />
                  </label>

                  <label>
                    Field type
                    <select
                      value={fieldData.field_type}
                      onChange={e => setFieldData({
                        ...fieldData,
                        field_type: e.target.value,
                        options: '',
                      })}
                    >
                      {FIELD_TYPES.map(type => (
                        <option key={type} value={type}>
                          {type.charAt(0).toUpperCase() + type.slice(1)}
                        </option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Placeholder
                    <input
                      maxLength="255"
                      value={fieldData.placeholder}
                      onChange={e => setFieldData({
                        ...fieldData,
                        placeholder: e.target.value,
                      })}
                      placeholder="e.g. Enter your full name"
                    />
                  </label>

                  {CHOICE_TYPES.includes(fieldData.field_type) && (
                    <label>
                      Options (one option per line)
                      <textarea
                        required
                        value={fieldData.options}
                        onChange={e => setFieldData({
                          ...fieldData,
                          options: e.target.value,
                        })}
                        placeholder={'Fresher\nExperienced'}
                      />
                      <span className="field-hint">
                        Each line becomes one selectable option.
                      </span>
                    </label>
                  )}

                  <label className="required-toggle">
                    <input
                      type="checkbox"
                      checked={fieldData.is_required}
                      onChange={e => setFieldData({
                        ...fieldData,
                        is_required: e.target.checked,
                      })}
                    />
                    Required field
                  </label>

                  <button
                    className="primary-btn full-btn"
                    disabled={addingField}
                  >
                    {addingField ? 'Adding...' : '+ Add field'}
                  </button>
                </form>
              </section>

              <section className="panel fields-panel">
                <div className="section-heading">
                  <div>
                    <h2>Form fields</h2>
                    <span className="field-hint">
                      {fields.length} field{fields.length === 1 ? '' : 's'}
                    </span>
                  </div>
                </div>

                {builderLoading && (
                  <p className="empty-state">Loading fields...</p>
                )}

                {!builderLoading && fields.length === 0 && (
                  <div className="empty-state">
                    <div className="empty-icon">＋</div>
                    <h3>No fields yet</h3>
                    <p>Add your first field using the panel.</p>
                  </div>
                )}

                {!builderLoading && fields.map((field, index) => (
                  <article className="field-card" key={field.id}>
                    <div className="field-card-info">
                      <strong>{index + 1}. {field.label}</strong>
                      <span>
                        {field.field_type}
                        {field.is_required ? ' · Required' : ' · Optional'}
                      </span>

                      {field.options?.length > 0 && (
                        <div className="option-preview">
                          {field.options.map(option => (
                            <span key={option.id}>
                              {option.option_label}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="field-actions">
                      <button
                        type="button"
                        title="Move up"
                        disabled={index === 0}
                        onClick={() => moveField(index, -1)}
                      >
                        ↑
                      </button>
                      <button
                        type="button"
                        title="Move down"
                        disabled={index === fields.length - 1}
                        onClick={() => moveField(index, 1)}
                      >
                        ↓
                      </button>
                      <button
                        type="button"
                        className="delete-field"
                        onClick={() => deleteField(field.id)}
                      >
                        Delete
                      </button>
                    </div>
                  </article>
                ))}
              </section>
            </div>
          </>
        ) : (
          <>
            <div className="welcome-row">
              <div>
                <p className="eyebrow">WORKSPACE</p>
                <h1>Dashboard</h1>
                <p className="subtitle">
                  Manage your forms and workflows.
                </p>
              </div>

              <button
                className="primary-btn"
                onClick={() => {
                  setShowCreate(!showCreate)
                  setError('')
                  setSuccess('')
                }}
              >
                + Create form
              </button>
            </div>

            {error && <div className="alert error">{error}</div>}
            {success && <div className="alert success">{success}</div>}

            {showCreate && (
              <section className="panel create-panel">
                <h2>Create a new form</h2>
                <form onSubmit={createForm}>
                  <label>
                    Form title
                    <input
                      required
                      minLength="3"
                      maxLength="200"
                      value={formData.title}
                      onChange={e => setFormData({
                        ...formData,
                        title: e.target.value,
                      })}
                      placeholder="e.g. Internship Application"
                    />
                  </label>

                  <label>
                    Description
                    <textarea
                      maxLength="5000"
                      value={formData.description}
                      onChange={e => setFormData({
                        ...formData,
                        description: e.target.value,
                      })}
                      placeholder="Describe the purpose of this form"
                    />
                  </label>

                  <div className="form-actions">
                    <button
                      type="button"
                      className="secondary-btn"
                      onClick={() => setShowCreate(false)}
                    >
                      Cancel
                    </button>
                    <button className="primary-btn" disabled={loading}>
                      {loading ? 'Creating...' : 'Create form'}
                    </button>
                  </div>
                </form>
              </section>
            )}

            <div className="stats-grid">
              <div className="stat-card">
                <span>Total forms</span>
                <strong>{forms.length}</strong>
              </div>
              <div className="stat-card">
                <span>Draft forms</span>
                <strong>
                  {forms.filter(f => f.status === 'draft').length}
                </strong>
              </div>
              <div className="stat-card">
                <span>Published forms</span>
                <strong>
                  {forms.filter(f => f.status === 'published').length}
                </strong>
              </div>
            </div>

            <section className="forms-section">
              <div className="section-heading">
                <h2>Your forms</h2>
                <span>{forms.length} total</span>
              </div>

              {loading && (
                <p className="empty-state">Loading forms...</p>
              )}

              {!loading && forms.length === 0 && (
                <div className="empty-state">
                  <div className="empty-icon">＋</div>
                  <h3>No forms created yet</h3>
                  <p>Create your first form to get started.</p>
                </div>
              )}

              <div className="forms-grid">
                {forms.map(form => (
                  <article className="form-card" key={form.id}>
                    <div className="form-card-top">
                      <span className={`status ${form.status}`}>
                        {form.status}
                      </span>
                      <span className="form-icon">▤</span>
                    </div>

                    <h3>{form.title}</h3>
                    <p>{form.description || 'No description provided.'}</p>

                    <div className="form-card-bottom">
                      <span>
                        Created {new Date(form.created_at).toLocaleDateString()}
                      </span>
                      <div className="card-actions">
                        {form.status === 'draft' && (
                          <button
                            className="edit-form-btn"
                            onClick={() => openBuilder(form)}
                          >
                            Edit form
                          </button>
                        )}

                        {form.status === 'published' && (
                          <button
                            className="edit-form-btn"
                            onClick={() => openResponses(form)}
                          >
                            View Responses
                          </button>
                        )}
                        {form.status !== 'archived' && (
                          <button onClick={() => archiveForm(form.id)}>
                            Archive
                          </button>
                        )}
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </section>
          </>
        )}
      </section>
    </main>
  )
}

export default App
