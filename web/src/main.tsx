import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import faviconUrl from '../../design/icon-light.svg'
import './index.css'
import App from './App.tsx'

const favicon = document.createElement('link')
favicon.rel = 'icon'
favicon.href = faviconUrl
document.head.append(favicon)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
