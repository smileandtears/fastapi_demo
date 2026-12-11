const LEAVES = [
  { left: '6%', width: '30px', height: '30px', color: '#b8442f', dx: '70px', rot: '400deg', o: '.5', duration: '16s', delay: '-3s' },
  { left: '16%', width: '22px', height: '22px', color: '#a63c2f', dx: '40px', rot: '320deg', o: '.45', duration: '13s', delay: '-8s' },
  { left: '30%', width: '36px', height: '36px', color: '#c0563a', dx: '-30px', rot: '520deg', o: '.4', duration: '19s', delay: '-6s' },
  { left: '48%', width: '20px', height: '20px', color: '#8f2f1f', dx: '25px', rot: '280deg', o: '.5', duration: '12s', delay: '-1s' },
  { left: '62%', width: '28px', height: '28px', color: '#b8442f', dx: '60px', rot: '460deg', o: '.42', duration: '15s', delay: '-10s' },
  { left: '76%', width: '34px', height: '34px', color: '#a63c2f', dx: '-45px', rot: '380deg', o: '.48', duration: '18s', delay: '-4s' },
  { left: '88%', width: '24px', height: '24px', color: '#c0563a', dx: '-20px', rot: '340deg', o: '.44', duration: '14s', delay: '-7s' },
  { left: '94%', width: '26px', height: '26px', color: '#8f2f1f', dx: '-55px', rot: '440deg', o: '.4', duration: '17s', delay: '-12s' },
]

export default function MapleLeaves() {
  return (
    <>
      <svg xmlns="http://www.w3.org/2000/svg" style={{ display: 'none' }}>
        <symbol id="maple" viewBox="0 0 100 100">
          <path fill="currentColor" d="M50 2 L62 18 L88 16 L78 36 L96 56 L70 58 L78 84 L58 72 L50 70 L42 72 L22 84 L30 58 L4 56 L22 36 L12 16 L38 18 Z" />
          <path fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round" d="M50 70 L50 96" />
        </symbol>
      </svg>
      {LEAVES.map((leaf) => (
        <span
          key={leaf.left}
          className="leaf"
          style={{
            left: leaf.left,
            width: leaf.width,
            height: leaf.height,
            color: leaf.color,
            '--dx': leaf.dx,
            '--rot': leaf.rot,
            '--o': leaf.o,
            animationDuration: leaf.duration,
            animationDelay: leaf.delay,
          }}
        >
          <svg viewBox="0 0 100 100"><use href="#maple" /></svg>
        </span>
      ))}
    </>
  )
}
