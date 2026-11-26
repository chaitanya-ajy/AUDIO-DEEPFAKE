import { Link } from 'react-router-dom'
import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'

const FEATURES = [
  {
    num: '01',
    title: 'Upload or record',
    desc: 'Choose a clip from your device or record directly in your browser to get started.',
  },
  {
    num: '02',
    title: 'Voice authenticity analysis',
    desc: 'When the model checkpoint is installed, the detector checks for patterns associated with synthetic speech.',
  },
  {
    num: '03',
    title: 'Confidence you can read',
    desc: 'Get a plain verdict plus a confidence score and probability breakdown, not just a black-box label.',
  },
  {
    num: '04',
    title: 'Any common format',
    desc: 'Analyze common audio formats including WAV, MP3, M4A, and FLAC.',
  },
  {
    num: '05',
    title: 'A focused review workflow',
    desc: 'Follow analysis progress, review the signal, and keep the result with your detection history.',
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

      <header className="hero home-hero">
        <div className="container">
          <div className="hero-grid">
            <div className="home-copy">
              <span className="eyebrow">
                <span className="waveform static" aria-hidden="true">
                  <span></span><span></span><span></span>
                </span>
                Audio authenticity, made clear
              </span>
              <h1>Find out whether a voice is <span>real.</span></h1>
              <p className="hero-desc">
                TRUEVOICE checks audio for signs of AI-generated or manipulated speech.
                Upload a clip or record one, then get a clear verdict with a confidence score.
              </p>
              <div className="hero-actions">
                <Link to="/detect" className="btn btn-primary home-primary-cta">
                  Start Detection
                  <span aria-hidden="true">↗</span>
                </Link>
                <a href="#how-it-works" className="home-text-link">See how it works <span aria-hidden="true">↓</span></a>
              </div>
              <div className="home-proof" aria-label="Key capabilities">
                <span><i aria-hidden="true">✓</i> Upload or record</span>
                <span><i aria-hidden="true">✓</i> Clear confidence score</span>
                <span><i aria-hidden="true">✓</i> Common audio formats</span>
              </div>
            </div>

            <div className="hero-visual home-signal-card" aria-label="Illustration of an audio waveform">
              <div className="signal-card-top">
                <div>
                  <span className="signal-overline">VOICE SIGNAL</span>
                  <strong>Audio authenticity check</strong>
                </div>
                <span className="signal-ready"><i></i> READY</span>
              </div>
              <div className="signal-file">
                <span className="signal-file-icon" aria-hidden="true">♫</span>
                <span><strong>voice_sample.wav</strong><small>Example signal · 00:08</small></span>
                <span className="signal-file-more" aria-hidden="true">•••</span>
              </div>
              <div className="signal-graph" aria-hidden="true">
                <div className="signal-grid-lines"></div>
                <div className="hero-waveform-big">
                  {Array.from({ length: 52 }).map((_, i) => {
                    const envelope = 0.24 + Math.pow(Math.sin((i / 51) * Math.PI), 0.8) * 0.76
                    const detail = 0.22 + Math.abs(Math.sin(i * 1.73) * Math.cos(i * 0.37)) * 0.78
                    return <span key={i} style={{ height: `${Math.max(8, envelope * detail * 100)}%` }} />
                  })}
                  <span className="signal-playhead"></span>
                </div>
              </div>
              <div className="signal-scale"><span>00:00</span><span>00:04</span><span>00:08</span></div>
              <div className="signal-card-bottom">
                <span><i className="signal-dot"></i> Waveform preview</span>
                <span>16 kHz analysis</span>
              </div>
            </div>
          </div>
        </div>
      </header>

      <section className="features" id="how-it-works">
        <div className="container">
          <div className="section-head">
            <div className="section-label">A clear process</div>
            <h2>From voice clip to useful answer</h2>
            <p>Start with an audio file. Review a result that is easy to understand and revisit.</p>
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
