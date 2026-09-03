import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'

const FEATURES = [
  {
    num: '01',
    title: 'Upload or record',
    desc: 'Drop an audio file, browse from your device, or record straight from your microphone — no conversion needed.',
  },
  {
    num: '02',
    title: 'Model-driven analysis',
    desc: 'Every clip is run through a voice-authenticity model trained to spot synthetic artifacts humans miss.',
  },
  {
    num: '03',
    title: 'Confidence you can read',
    desc: 'Get a plain verdict plus a confidence score and probability breakdown, not just a black-box label.',
  },
  {
    num: '04',
    title: 'Any common format',
    desc: 'WAV, MP3, M4A, and FLAC are all supported up to 25MB per file.',
  },
  {
    num: '05',
    title: 'Fast turnaround',
    desc: 'Most clips are analyzed in under ten seconds, so you can move on with your review.',
  },
  {
    num: '06',
    title: 'Built for review workflows',
    desc: 'Save results, revisit past uploads, and analyze the next file in one click.',
  },
]

export default function Home() {
  return (
    <>
      <Navbar />

      <header className="hero">
        <div className="container hero-grid">
          <div>
            <span className="eyebrow">
              <span className="waveform static" aria-hidden="true">
                <span></span><span></span><span></span>
              </span>
              Audio forensics, simplified
            </span>
            <h1>Tell real voices from synthetic ones — in seconds.</h1>
            <p className="hero-desc">
              Veritone analyzes uploaded or recorded audio and flags AI-generated
              or manipulated speech, returning a clear verdict with a confidence
              score behind every result.
            </p>
            <div className="hero-actions">
              <Link to="/detect" className="btn btn-primary">Start Detection</Link>
              <Link to="/register" className="btn btn-ghost">Create free account</Link>
            </div>
          </div>

          <div className="hero-visual">
            <div className="hero-visual-top">
              <span>NOW ANALYZING</span>
              <span>clip_0421.wav</span>
            </div>
            <div className="hero-waveform-big" aria-hidden="true">
              {Array.from({ length: 28 }).map((_, i) => (
                <span
                  key={i}
                  style={{
                    height: `${25 + Math.abs(Math.sin(i * 0.7)) * 75}%`,
                    animationDelay: `${-(i % 10) * 0.13}s`,
                  }}
                ></span>
              ))}
            </div>
            <div className="verdict-row">
              <span>Verdict: <span className="ok">Likely authentic</span></span>
              <span>Confidence: 96.4%</span>
            </div>
          </div>
        </div>
      </header>

      <section className="features" id="features">
        <div className="container">
          <div className="section-head">
            <div className="section-label">Features</div>
            <h2>Everything you need to check a clip</h2>
            <p>From upload to verdict, the whole workflow lives on one page.</p>
          </div>

          <div className="feature-grid">
            {FEATURES.map((f) => (
              <div className="feature-card" key={f.num}>
                <span className="feature-num">{f.num}</span>
                <h3>{f.title}</h3>
                <p>{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <Footer />
    </>
  )
}
