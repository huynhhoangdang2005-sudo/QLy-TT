(() => {
  let current = ''
  const poll = async () => {
    try {
      const response = await fetch('/api/dev-build-version', { cache: 'no-store' })
      if (!response.ok) return
      const { version } = await response.json()
      if (current && version !== current) location.reload()
      current = version
    } catch { /* The server may be restarting while source files are saved. */ }
  }
  poll()
  setInterval(poll, 1200)
})()
