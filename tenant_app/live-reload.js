(() => {
  let current = ''
  const poll = async () => {
    try {
      const response = await fetch('/api/tenant-ui-version', { cache: 'no-store' })
      if (!response.ok) return
      const { version } = await response.json()
      if (current && version !== current) location.reload()
      current = version
    } catch { /* Retry after transient network or server restarts. */ }
  }
  poll()
  setInterval(poll, 1200)
})()
