import { useEffect, useRef, useState } from 'react'
import { predict } from './lib/api'
import { T } from './i18n'

const Icon = ({ name, className = '', fill = false }) => (
  <span className={`material-symbols-outlined ${fill ? 'filled' : ''} ${className}`}>{name}</span>
)

function Logo() {
  return (
    <svg viewBox="0 0 36 36" className="w-9 h-9 shrink-0" aria-hidden="true">
      <rect width="36" height="36" rx="10" fill="#0F5C63" />
      <path d="M5 18c3.5-6 8-9 13-9s9.5 3 13 9c-3.5 6-8 9-13 9S8.5 24 5 18Z" fill="#FDF9F2" />
      <circle cx="18" cy="18" r="6" fill="#0F5C63" />
      <circle cx="18" cy="18" r="2.4" fill="#FEAD44" />
    </svg>
  )
}

function Header({ lang, setLang, tab, setTab }) {
  const ids = ['screen', 'camp', 'how']
  return (
    <header className="fixed top-0 w-full z-50 bg-surface-container-lowest/95 backdrop-blur-xl border-b border-surface-variant">
      <div className="h-16 max-w-6xl mx-auto px-margin sm:px-space-lg flex items-center justify-between gap-space-md">
        <div className="flex items-center gap-space-sm">
          <Logo />
          <span className="text-[20px] font-bold tracking-tight text-[#14232B]">NetraCheck</span>
        </div>
        <nav className="hidden md:flex items-center gap-space-sm">
          {ids.map((id, i) => (
            <button key={id} onClick={() => setTab(id)} aria-current={tab === id ? 'page' : undefined}
              className={`px-4 py-2 rounded-lg text-[14px] font-semibold transition-colors ${tab === id ? 'bg-primary-container text-on-primary' : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'}`}>
              {T[lang].nav[i]}
            </button>
          ))}
        </nav>
        <div role="group" aria-label="Language switch" className="inline-flex items-center h-10 rounded-full border border-surface-variant bg-surface-container-lowest p-1">
          {[['en', 'English'], ['hi', 'हिन्दी']].map(([code, label], i) => (
            <span key={code} className="inline-flex items-center">
              {i === 1 && <span className="text-outline-variant px-1 text-[12px] font-semibold">|</span>}
              <button type="button" onClick={() => setLang(code)}
                className={`px-3 h-8 rounded-full text-[12px] font-semibold tracking-wide transition-colors ${lang === code ? 'bg-primary-container text-on-primary' : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'}`}>
                {label}
              </button>
            </span>
          ))}
        </div>
      </div>
      {/* mobile nav */}
      <nav className="md:hidden flex gap-1 px-margin pb-2 overflow-x-auto bg-surface-container-lowest/95 border-b border-surface-variant">
        {ids.map((id, i) => (
          <button key={id} onClick={() => setTab(id)}
            className={`px-3 py-1.5 rounded-lg text-[13px] font-semibold whitespace-nowrap ${tab === id ? 'bg-primary-container text-on-primary' : 'text-on-surface-variant'}`}>
            {T[lang].nav[i]}
          </button>
        ))}
      </nav>
    </header>
  )
}

function Steps({ t }) {
  return (
    <div className="rounded-2xl bg-surface-container-lowest border border-[#E6E2DB] p-6 shadow-sm flex flex-col gap-5">
      <div className="flex flex-col gap-1">
        <span className="text-[13px] font-semibold text-[#0F5C63] uppercase tracking-wider">{t.howEyebrow}</span>
        <h2 className="text-[24px] font-bold text-[#14232B]">{t.howTitle}</h2>
      </div>
      <div className="flex flex-col gap-3">
        {t.steps.map(([title, text], i) => (
          <div key={title} className="flex items-start gap-4 p-4 rounded-xl bg-[#F7F3EC] border border-[#EAE5DE]">
            <div className="w-9 h-9 rounded-full bg-[#0F5C63] text-white flex items-center justify-center shrink-0 font-bold text-[15px]">{i + 1}</div>
            <div className="flex flex-col gap-0.5 min-w-0 pt-0.5">
              <h3 className="text-[16px] font-bold text-[#14232B]">{title}</h3>
              <p className="text-[14px] leading-relaxed text-[#3D4A52]">{text}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

const Disclaimer = ({ t }) => (
  <div className="flex items-center gap-3 px-5 py-3.5 rounded-xl bg-[#EDE7DD] border border-[#DDD5C7] text-[#14232B]">
    <Icon name="info" className="text-[20px] text-[#0F5C63] shrink-0" />
    <span className="text-[14px] font-semibold">{t.disclaimer}</span>
  </div>
)

function Result({ t, data, onAgain }) {
  const failed = !data.image_quality_ok
  const tone = failed
    ? { box: 'bg-[#FFF3DF] border-secondary-container', icon: 'photo_camera', color: 'text-secondary', title: t.retake, text: t.retakeText }
    : data.referable
      ? { box: 'bg-error-container border-[#F0B4AE]', icon: 'priority_high', color: 'text-error', title: t.refer, text: t.referText }
      : { box: 'bg-primary-fixed border-[#8FD0D8]', icon: 'check_circle', color: 'text-primary-container', title: t.noRefer, text: t.noReferText }
  return (
    <section id="result" className="w-full py-space-lg flex flex-col gap-space-md">
      <div className={`rounded-2xl border p-6 flex items-start gap-4 ${tone.box}`}>
        <Icon name={tone.icon} fill className={`text-[36px] ${tone.color}`} />
        <div className="flex flex-col gap-1">
          <span className="text-[13px] font-semibold uppercase tracking-wider text-[#14232B]/70">{t.resultTitle}</span>
          <h2 className="text-[28px] leading-9 font-bold text-[#14232B] tracking-tight">{tone.title}</h2>
          <p className="text-[16px] text-[#3D4A52] max-w-2xl">{tone.text}</p>
          {data.warnings?.length > 0 && (
            <ul className="mt-2 list-disc pl-5 text-[14px] text-[#3D4A52]">{data.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
          )}
        </div>
      </div>

      {!failed && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-md">
          <div className="lg:col-span-6 rounded-2xl bg-surface-container-lowest border border-[#E6E2DB] p-6 flex flex-col gap-5">
            <div className="grid grid-cols-2 gap-3">
              {[[t.risk, `${(data.risk * 100).toFixed(1)}%`], [t.cutoff, `${(data.cutoff * 100).toFixed(1)}%`]].map(([k, v]) => (
                <div key={k} className="p-4 rounded-xl bg-[#F7F3EC] border border-[#EAE5DE]">
                  <div className="text-[13px] font-semibold text-[#55636D]">{k}</div>
                  <div className="text-[28px] font-bold text-[#14232B] tracking-tight">{v}</div>
                </div>
              ))}
            </div>
            <div className="flex flex-col gap-3">
              <h3 className="text-[16px] font-bold text-[#14232B]">{t.probs}</h3>
              {data.grade_probabilities.map((p, i) => (
                <div key={i} className="flex items-center gap-3 text-[14px]">
                  <span className={`w-28 shrink-0 ${i === data.predicted_grade ? 'font-bold text-[#14232B]' : 'text-[#3D4A52]'}`}>{t.grades[i]}</span>
                  <div className="flex-1 h-2.5 rounded-full bg-[#EAE5DE] overflow-hidden">
                    <div className={`h-full rounded-full ${i === data.predicted_grade ? 'bg-[#0F5C63]' : 'bg-[#90D1D9]'}`} style={{ width: `${Math.max(p * 100, 1)}%` }} />
                  </div>
                  <span className="w-12 text-right tabular-nums text-[#3D4A52]">{(p * 100).toFixed(1)}%</span>
                </div>
              ))}
            </div>
          </div>
          {data.heatmap_png_base64 && (
            <div className="lg:col-span-6 rounded-2xl bg-surface-container-lowest border border-[#E6E2DB] p-6 flex flex-col gap-3">
              <h3 className="text-[16px] font-bold text-[#14232B]">{t.heat}</h3>
              <img alt={t.heat} className="w-full max-w-sm mx-auto rounded-xl border border-[#DDD5C7]" src={`data:image/png;base64,${data.heatmap_png_base64}`} />
              <p className="text-[14px] text-[#55636D]">{t.heatNote}</p>
            </div>
          )}
        </div>
      )}
      <div className="flex flex-col sm:flex-row sm:items-center gap-3 justify-between">
        <Disclaimer t={t} />
        <button onClick={onAgain} className="inline-flex items-center justify-center gap-2 min-h-[48px] px-6 rounded-xl border border-[#0F5C63] text-[#0F5C63] bg-white font-medium text-[15px] hover:bg-[#F2ECE0] transition-all">
          <Icon name="refresh" className="text-[20px]" />{t.again}
        </button>
      </div>
    </section>
  )
}

function Screen({ t }) {
  const input = useRef(null)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [drag, setDrag] = useState(false)

  useEffect(() => {
    if (!file) return setPreview(null)
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const pick = (f) => { if (f) { setFile(f); setResult(null); setError(null) } }
  const open = (capture) => {
    capture ? input.current.setAttribute('capture', 'environment') : input.current.removeAttribute('capture')
    input.current.click()
  }
  const useSample = async () => {
    const blob = await (await fetch('/samples/referable.png')).blob()
    pick(new File([blob], 'sample_retina.png', { type: 'image/png' }))
  }
  const run = async () => {
    setBusy(true); setError(null); setResult(null)
    try {
      setResult(await predict(file))
      setTimeout(() => document.getElementById('result')?.scrollIntoView({ behavior: 'smooth' }), 50)
    } catch (e) {
      setError(e.message === 'network' ? t.errNet : e.message)
    } finally { setBusy(false) }
  }
  const reset = () => { setFile(null); setResult(null); setError(null); window.scrollTo({ top: 0, behavior: 'smooth' }) }

  return (
    <div className="flex flex-col w-full">
      <section className="w-full py-space-lg">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-xl items-start">
          <div className="lg:col-span-6 flex flex-col items-start gap-space-md">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#EAE4D9] border border-[#DDD5C7]">
              <Icon name="visibility" fill className="text-[#0F5C63] text-[18px]" />
              <span className="text-[14px] font-semibold text-[#14232B] uppercase tracking-wider">{t.badge}</span>
            </div>
            <div className="flex flex-col gap-2 pt-1">
              <h1 className="text-[34px] leading-[40px] sm:text-[44px] sm:leading-[50px] font-bold text-[#14232B] tracking-tight">{t.h1}</h1>
              <p className="text-[16px] leading-[26px] text-[#3D4A52] max-w-xl">{t.sub}</p>
            </div>

            <div
              onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
              onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]) }}
              className={`w-full border-2 border-dashed p-6 rounded-2xl flex flex-col items-center justify-center gap-3 transition ${drag ? 'border-[#0F5C63] bg-[#F4EEE3]' : 'border-[#C8C0B2] bg-[#FAF6EE] hover:bg-[#F4EEE3]'}`}>
              <div className="flex flex-col sm:flex-row items-center gap-3 w-full justify-center">
                <button type="button" onClick={() => open(true)} className="inline-flex items-center justify-center gap-2 min-h-[48px] py-3.5 px-6 rounded-xl bg-[#0F5C63] text-white font-semibold text-[15px] shadow-sm hover:bg-[#0c4b51] transition-all w-full sm:w-auto">
                  <Icon name="photo_camera" className="text-[20px]" /><span>{t.capture}</span>
                </button>
                <button type="button" onClick={() => open(false)} className="inline-flex items-center justify-center gap-2 min-h-[48px] py-3.5 px-6 rounded-xl border border-[#0F5C63] text-[#0F5C63] bg-white font-medium text-[15px] shadow-sm hover:bg-[#F2ECE0] transition-all w-full sm:w-auto">
                  <Icon name="upload_file" className="text-[20px]" /><span>{t.upload}</span>
                </button>
              </div>
              <p className="text-[14px] text-[#55636D] mt-1">{t.drag}</p>
              <button type="button" onClick={useSample} className="text-[14px] font-medium text-[#0F5C63] underline hover:text-[#0c4b51] transition">{t.sample}</button>
              <input ref={input} type="file" accept="image/*" aria-label={t.upload} className="hidden" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = '' }} />
            </div>

            {file && (
              <div className="w-full p-space-md rounded-xl bg-primary-fixed text-on-primary-fixed flex items-center gap-space-md shadow-sm">
                {preview && <img src={preview} alt="" className="w-12 h-12 rounded-lg object-cover border border-[#8FD0D8] shrink-0" />}
                <div className="flex flex-col min-w-0 flex-1">
                  <span className="text-[14px] font-semibold truncate">{file.name}</span>
                  <span className="text-[14px]">{t.ready}</span>
                </div>
                <button type="button" onClick={run} disabled={busy} className="inline-flex items-center gap-2 min-h-[44px] px-5 rounded-xl bg-[#0F5C63] text-white font-semibold text-[14px] hover:bg-[#0c4b51] disabled:opacity-70 disabled:cursor-wait transition-all shrink-0">
                  {busy && <span className="w-4 h-4 rounded-full border-2 border-white/40 border-t-white animate-spin" />}
                  {busy ? t.checking : t.check}
                </button>
              </div>
            )}
            {error && (
              <div role="alert" className="w-full flex items-start gap-3 p-4 rounded-xl bg-error-container text-on-error-container text-[14px] font-medium">
                <Icon name="error" className="text-[20px] shrink-0" /><span>{error}</span>
              </div>
            )}

            <div className="w-full flex items-center gap-3.5 p-3 rounded-xl bg-[#F7F3EC] border border-[#E6E2DB]">
              <img alt="" className="w-11 h-11 rounded-lg shrink-0 object-cover border border-[#DDD5C7]" src="/samples/clear.png" />
              <p className="text-[13.5px] leading-snug text-[#3D4A52]"><span className="font-semibold text-[#14232B]">{t.guide}</span> {t.guideText}</p>
            </div>
            <div className="flex flex-col gap-1.5 pt-1">
              <div className="inline-flex items-center gap-2">
                <Icon name="lock" className="text-[17px] text-[#0F5C63]" />
                <span className="text-[14px] text-[#3D4A52] font-medium">{t.notStored}</span>
              </div>
              <p className="text-[14px] text-[#4A555E] pl-6">{t.tested}</p>
            </div>
          </div>

          <div className="lg:col-span-6 flex flex-col gap-space-md">
            <Steps t={t} />
            <Disclaimer t={t} />
          </div>
        </div>
      </section>
      {result && <Result t={t} data={result} onAgain={reset} />}
    </div>
  )
}

const Soon = ({ t }) => (
  <div className="rounded-2xl bg-surface-container-lowest border border-[#E6E2DB] p-8 text-center flex flex-col items-center gap-2 mt-space-lg">
    <Icon name="construction" className="text-[32px] text-[#0F5C63]" />
    <h2 className="text-[24px] font-bold text-[#14232B]">{t.soonTitle}</h2>
    <p className="text-[#3D4A52]">{t.soonText}</p>
  </div>
)

export default function App() {
  const [lang, setLang] = useState('en')
  const [tab, setTab] = useState('screen')
  const t = T[lang]
  useEffect(() => { document.documentElement.lang = lang }, [lang])
  return (
    <div className="min-h-screen flex flex-col justify-between">
      <Header lang={lang} setLang={setLang} tab={tab} setTab={setTab} />
      <main className="w-full pt-16 md:pt-16 bg-surface flex-1 flex flex-col">
        <div className="max-w-6xl mx-auto w-full px-margin sm:px-space-lg py-space-xl max-md:pt-[4.5rem]">
          {tab === 'screen' && <Screen t={t} />}
          {tab === 'how' && <div className="max-w-xl mx-auto mt-space-lg"><Steps t={t} /></div>}
          {tab === 'camp' && <Soon t={t} />}
        </div>
      </main>
      <footer className="w-full bg-surface-container-low border-t border-surface-variant py-space-lg">
        <div className="max-w-6xl mx-auto px-margin sm:px-space-lg flex flex-col sm:flex-row items-center justify-between gap-space-md">
          <span className="text-[14px] font-medium text-[#424F57]">{t.footer}</span>
          <span className="text-[14px] font-medium text-[#424F57]">{t.footerR}</span>
        </div>
      </footer>
    </div>
  )
}
