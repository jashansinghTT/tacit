const POINTS = [
  { title: 'The supply', body: 'Skill data from inside plants, given with consent. Raw video never leaves the box; only motion, gaze and text do. The box is the only way in.' },
  { title: 'Royalties', body: 'Experts are paid on every licence, so they opt in and keep recording. The ledger is in the product, not a promise.' },
  { title: 'Provenance', body: 'Every listed skill carries a consent record and a VGGT certificate that it came from a real camera, not a generator. That is what makes it licensable.' },
  { title: 'The library effect', body: 'Every plant adds skills. More skills bring more robot makers, and more buyers make recording worth more to the next expert.' },
  { title: 'The box', body: 'Nine models on four Tenstorrent chips, local and measured. Running locally is the entry ticket; the four above are the moat.' },
]

export function Moat() {
  return (
    <section className="relative border-t border-line" id="moat" data-testid="landing-moat">
      <div className="mx-auto grid max-w-[1440px] gap-16 px-6 py-28 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)] lg:gap-24 lg:px-10 lg:py-40">
        <div className="lg:sticky lg:top-28 lg:self-start">
          <div className="eyebrow">Why it is hard to copy</div>
          <h2 className="mt-6 text-[clamp(2.5rem,5.2vw,4.75rem)] leading-[1] font-medium tracking-[-0.045em] text-fg">
            <span className="block">Anyone can run a model.</span>
            <span className="block text-fg-subtle">Nobody else has the skills.</span>
          </h2>
          <p className="mt-8 max-w-md text-[17px] leading-relaxed text-fg-muted">
            The data that teaches robots to work with their hands is inside plants, in the hands of people who have never been asked. Tacit is how it gets out, with consent, proof and pay.
          </p>
        </div>
        <ol className="border-t border-line lg:mt-14">
          {POINTS.map((p, i) => (
            <li key={p.title} className="grid grid-cols-[2.5rem_1fr] gap-4 border-b border-line py-8">
              <span className="telemetry pt-1.5 text-[11px] text-fg-faint">{String(i + 1).padStart(2, '0')}</span>
              <div>
                <h3 className="text-xl font-medium tracking-[-0.025em] text-fg">{p.title}</h3>
                <p className="mt-2 max-w-lg text-[15px] leading-relaxed text-fg-muted">{p.body}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
