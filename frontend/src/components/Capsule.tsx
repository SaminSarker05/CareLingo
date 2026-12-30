/** The two-tone capsule. Colors come from --a and --b on any ancestor. */
export default function Capsule({ size = 28, className = '' }: { size?: number; className?: string }) {
  return (
    <span
      aria-hidden
      className={`inline-block shrink-0 -rotate-45 rounded-full ${className}`}
      style={{
        width: size,
        height: size / 2,
        background: 'linear-gradient(90deg, var(--a, #2b4fd8) 50%, var(--b, #ffd25e) 50%)',
      }}
    />
  );
}
