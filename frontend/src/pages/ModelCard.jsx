import Navbar from '../components/Navbar.jsx'
import Footer from '../components/Footer.jsx'

export default function ModelCard() {
  return (
    <>
      <Navbar />

      <div className="model-card-shell">
        <div className="container">
          <div className="model-card-header">
            <div className="section-label">Model Card</div>
            <h1>How Veritone Works</h1>
            <p>
              A complete overview of the model architecture, training methodology, and
              intended use cases for our audio deepfake detection system.
            </p>
          </div>

          <div className="model-card-section">
            <h2>Model Details</h2>
            <div className="model-meta">
              <div className="meta-item">
                <span className="meta-label">Model Type</span>
                <span className="meta-value">Wav2Vec2-Large (Anti-Deepfake)</span>
              </div>
              <div className="meta-item">
                <span className="meta-label">Architecture</span>
                <span className="meta-value">Transformer (24 layers, 1024 hidden)</span>
              </div>
              <div className="meta-item">
                <span className="meta-label">Input</span>
                <span className="meta-value">16 kHz mono audio</span>
              </div>
              <div className="meta-item">
                <span className="meta-label">Output</span>
                <span className="meta-value">2-class probability (Real / Fake)</span>
              </div>
              <div className="meta-item">
                <span className="meta-label">Source</span>
                <span className="meta-value">nii-yamagishilab/wav2vec-large-anti-deepfake</span>
              </div>
              <div className="meta-item">
                <span className="meta-label">License</span>
                <span className="meta-value">CC-BY-NC-SA-4.0</span>
              </div>
            </div>
          </div>

          <div className="model-card-section">
            <h2>Intended Use</h2>
            <p>
              This model is designed to detect AI-generated or synthetic speech in audio recordings.
              Primary use cases include:
            </p>
            <ul>
              <li>Verifying the authenticity of voice recordings in journalism and media</li>
              <li>Detecting voice fraud in phone calls and customer service interactions</li>
              <li>Auditing synthetic voice content in social media and entertainment</li>
              <li>Supporting forensic analysis in legal and security investigations</li>
            </ul>
          </div>

          <div className="model-card-section">
            <h2>How It Works</h2>
            <ol className="process-list">
              <li>
                <strong>Audio Preprocessing</strong>: Uploaded audio is decoded to 16 kHz mono
                float32 PCM using FFmpeg.
              </li>
              <li>
                <strong>Feature Extraction</strong>: The Wav2Vec2 feature extractor processes
                the raw waveform through 7 convolutional layers.
              </li>
              <li>
                <strong>Transformer Encoding</strong>: 24 transformer layers with self-attention
                analyze the temporal patterns in the audio.
              </li>
              <li>
                <strong>Classification</strong>: The encoder output is pooled and passed through
                a linear layer to produce real/fake probabilities.
              </li>
              <li>
                <strong>Post-processing</strong>: Softmax normalization produces a 0-100% score
                for each class.
              </li>
            </ol>
          </div>

          <div className="model-card-section">
            <h2>Limitations</h2>
            <ul>
              <li>
                <strong>Language</strong>: Performance may vary across languages; the model
                is primarily trained on English speech.
              </li>
              <li>
                <strong>Audio Quality</strong>: Heavy compression, noise, or very short clips
                (&lt;1 second) may reduce accuracy.
              </li>
              <li>
                <strong>Novel Attacks</strong>: The model may not detect newly developed
                synthesis methods not present in the training data.
              </li>
              <li>
                <strong>Adversarial Audio</strong>: Audio specifically crafted to fool deepfake
                detectors may evade detection.
              </li>
            </ul>
          </div>

          <div className="model-card-section">
            <h2>Ethical Considerations</h2>
            <p>
              Veritone is designed to be a tool to assist human judgment, not replace it.
              Detection results should be considered as one piece of evidence among many, and
              not used as sole proof of authenticity or fraud.
            </p>
            <p>
              We are committed to transparency and continuous improvement. If you encounter
              cases where the model produces incorrect results, please use the feedback feature
              to help us improve.
            </p>
          </div>

          <div className="model-card-section">
            <h2>Performance</h2>
            <p>
              The underlying model is based on the wav2vec-large-anti-deepfake checkpoint
              from the NII Yamagishi Lab, which has been shown to achieve strong performance
              on standard deepfake detection benchmarks.
            </p>
            <p>
              Specific performance metrics will vary depending on the characteristics of the
              audio being analyzed. For optimal results, ensure clear audio with minimal
              background noise.
            </p>
          </div>
        </div>
      </div>

      <Footer />
    </>
  )
}