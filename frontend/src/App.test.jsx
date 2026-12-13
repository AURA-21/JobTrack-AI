import React, { act } from 'react'
import { createRoot } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App.jsx'

describe('JobTrack dashboard', () => {
  let root, host, records, nextId
  beforeEach(() => {
    globalThis.IS_REACT_ACT_ENVIRONMENT = true
    vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
    records = []; nextId = 1
    vi.stubGlobal('fetch', vi.fn(async (url, options = {}) => {
      const path = new URL(url).pathname.replace('/api', '')
      const method = options.method || 'GET'
      let payload
      if (path === '/applications' && method === 'GET') payload = records.map(record => ({ ...record }))
      else if (path === '/stats') payload = { total: records.length, upcoming_interviews: records.filter(x => x.interview_date && !['Rejected', 'Selected'].includes(x.status)).length, by_status: Object.fromEntries(['Applied','Assessment','Interview','Selected','Rejected'].map(s => [s, records.filter(x => x.status === s).length])) }
      else if (path === '/applications' && method === 'POST') { const item = { ...JSON.parse(options.body), id: nextId++ }; records.push(item); payload = item }
      else if (path.startsWith('/applications/') && method === 'PUT') { const id = Number(path.split('/').pop()); records = records.map(x => x.id === id ? { ...JSON.parse(options.body), id } : x); payload = records.find(x => x.id === id) }
      else if (path.startsWith('/applications/') && method === 'DELETE') { records = records.filter(x => x.id !== Number(path.split('/').pop())); return { ok: true, status: 204 } }
      return { ok: true, status: 200, json: async () => payload }
    }))
    vi.stubGlobal('confirm', () => true)
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host)
  })
  afterEach(async () => { await act(async () => root.unmount()); host.remove(); vi.unstubAllGlobals() })

  it('creates, searches, filters, edits and deletes an application while refreshing the dashboard', async () => {
    await act(async () => root.render(<App />))
    await act(async () => new Promise(resolve => setTimeout(resolve, 0)))
    const add = [...host.querySelectorAll('button')].find(b => b.textContent.includes('Add application'))
    await act(async () => add.click())
    const set = (placeholder, value) => { const input = host.querySelector(`[placeholder="${placeholder}"]`); Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(input, value); input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true })) }
    await act(async () => { set('e.g. Acme Inc.', 'Acme'); set('e.g. Product Designer', 'Engineer'); set('e.g. New York, NY', 'Remote') })
    const date = host.querySelector('input[type="date"]'); await act(async () => { Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(date, '2026-06-02'); date.dispatchEvent(new Event('input', { bubbles: true })); date.dispatchEvent(new Event('change', { bubbles: true })) })
    await act(async () => host.querySelector('form').requestSubmit())
    await act(async () => new Promise(resolve => setTimeout(resolve, 0)))
    expect(records).toHaveLength(1)
    expect(host.textContent).toContain('Acme')
    expect(host.textContent).toContain('1')
    const search = host.querySelector('[aria-label="Search applications"]')
    const setNative = (element, value) => { const proto = element.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype; Object.getOwnPropertyDescriptor(proto, 'value').set.call(element, value); element.dispatchEvent(new Event('input', { bubbles: true })); element.dispatchEvent(new Event('change', { bubbles: true })) }
    await act(async () => setNative(search, 'missing'))
    expect(host.textContent).toContain('No applications match your search.')
    await act(async () => setNative(search, ''))
    const edit = host.querySelector('[aria-label="Edit Acme"]')
    await act(async () => edit.click())
    const status = host.querySelector('form select')
    await act(async () => setNative(status, 'Interview'))
    await act(async () => host.querySelector('form').requestSubmit())
    await act(async () => new Promise(resolve => setTimeout(resolve, 0)))
    expect(records[0].status).toBe('Interview')
    const filter = [...host.querySelectorAll('select')].find(s => [...s.options].some(o => o.value === 'All statuses'))
    await act(async () => setNative(filter, 'Interview'))
    expect(host.textContent).toContain('Acme')
    await act(async () => host.querySelector('[aria-label="Delete Acme"]').click())
    await act(async () => new Promise(resolve => setTimeout(resolve, 0)))
    expect(records).toHaveLength(0)
    expect(host.textContent).toContain('Your next opportunity belongs here')
  })
})
