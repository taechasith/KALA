import { motion } from "framer-motion"

const AARO_URL = "https://www.aaro.mil/Submit-A-Report/"

const STEPS = [
  { id: "01", label: "DOCUMENT", desc: "Capture date, time, location, duration, direction of travel" },
  { id: "02", label: "PRESERVE", desc: "Save original photo/video files — do not crop or filter" },
  { id: "03", label: "WITNESS", desc: "Collect contact info of other observers if present" },
  { id: "04", label: "SUBMIT", desc: "File official report via AARO secure portal" },
]

export default function SubmitEvidence() {
  return (
    <section
      className="min-h-screen flex flex-col items-center justify-center px-4 py-24 relative"
      style={{ background: "linear-gradient(180deg, #061116 0%, rgba(6,17,22,0.97) 100%)" }}
    >
      <div
        className="absolute inset-0 pointer-events-none"
        style={{ background: "radial-gradient(ellipse 70% 50% at 50% 50%, rgba(244,181,31,0.04), transparent)" }}
      />

      <div className="relative w-full max-w-3xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.7 }}
          className="text-center mb-14"
        >
          <p className="font-mono text-[0.55rem] tracking-[0.42em] mb-3" style={{ color: "rgba(79,137,147,0.65)" }}>
            AARO · ALL-DOMAIN ANOMALY RESOLUTION OFFICE
          </p>
          <h2 className="font-poster text-[clamp(2.4rem,7vw,5rem)] leading-none tracking-[0.1em] mb-4" style={{ color: "#F4B51F" }}>
            SUBMIT EVIDENCE
          </h2>
          <div className="w-24 h-px mx-auto mb-6" style={{ background: "rgba(244,181,31,0.25)" }} />
          <p className="font-mono text-xs leading-relaxed max-w-lg mx-auto" style={{ color: "rgba(233,243,241,0.55)" }}>
            Witnessed anomalous aerial phenomena? AARO is the official U.S. government body for UAP reporting.
            Your data contributes to the national intelligence record.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-12">
          {STEPS.map(({ id, label, desc }, i) => (
            <motion.div
              key={id}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: i * 0.1 }}
              className="p-5 rounded-xl"
              style={{
                background: "rgba(6,17,22,0.8)",
                border: "1px solid rgba(79,137,147,0.15)",
              }}
            >
              <div className="flex items-start gap-4">
                <span
                  className="font-poster text-2xl leading-none shrink-0"
                  style={{ color: "rgba(244,181,31,0.35)" }}
                >
                  {id}
                </span>
                <div>
                  <p className="font-mono text-[0.6rem] tracking-[0.3em] mb-1" style={{ color: "#F4B51F" }}>{label}</p>
                  <p className="font-mono text-[0.65rem] leading-relaxed" style={{ color: "rgba(233,243,241,0.45)" }}>{desc}</p>
                </div>
              </div>
            </motion.div>
          ))}
        </div>

        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5, delay: 0.35 }}
          className="flex flex-col items-center gap-5"
        >
          <div
            className="w-full p-6 rounded-2xl text-center"
            style={{
              background: "rgba(244,181,31,0.04)",
              border: "1px solid rgba(244,181,31,0.2)",
              boxShadow: "0 0 48px rgba(244,181,31,0.06)",
            }}
          >
            <p className="font-mono text-[0.6rem] tracking-[0.35em] mb-5" style={{ color: "rgba(79,137,147,0.6)" }}>
              SECURE OFFICIAL CHANNEL · ENCRYPTED · ANONYMITY AVAILABLE
            </p>

            <a
              href={AARO_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-3 px-10 py-4 rounded-xl font-mono text-sm tracking-[0.22em] transition-all duration-300"
              style={{
                background: "rgba(244,181,31,0.12)",
                border: "1px solid rgba(244,181,31,0.45)",
                color: "#F4B51F",
                boxShadow: "0 0 24px rgba(244,181,31,0.1)",
              }}
              onMouseEnter={e => {
                e.currentTarget.style.background = "rgba(244,181,31,0.2)"
                e.currentTarget.style.boxShadow = "0 0 40px rgba(244,181,31,0.22)"
              }}
              onMouseLeave={e => {
                e.currentTarget.style.background = "rgba(244,181,31,0.12)"
                e.currentTarget.style.boxShadow = "0 0 24px rgba(244,181,31,0.1)"
              }}
            >
              <span style={{ fontSize: "1rem" }}>⬡</span>
              FILE AARO REPORT
              <motion.span
                animate={{ x: [0, 4, 0] }}
                transition={{ repeat: Infinity, duration: 1.8, ease: "easeInOut" }}
                style={{ fontSize: "0.75rem" }}
              >
                →
              </motion.span>
            </a>

            <p className="mt-4 font-mono text-[0.5rem] tracking-[0.2em]" style={{ color: "rgba(79,137,147,0.35)" }}>
              aaro.mil/Submit-A-Report
            </p>
          </div>

          <div className="flex items-center gap-6 font-mono text-[0.5rem] tracking-[0.18em]" style={{ color: "rgba(79,137,147,0.3)" }}>
            <span>10 USC § 118b</span>
            <span style={{ color: "rgba(79,137,147,0.15)" }}>·</span>
            <span>NDAA 2022 § 1683</span>
            <span style={{ color: "rgba(79,137,147,0.15)" }}>·</span>
            <span>NDAA 2023 § 1673</span>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
