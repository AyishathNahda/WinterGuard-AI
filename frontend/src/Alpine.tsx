// Fixed coordinates keep the tree line identical across renders and screen sizes.
function Pines({ x, y, count, height, gap }: {
  x: number, y: number, count: number, height: number, gap: number
}) {
  return Array.from({ length: count }, (_, i) => {
    const scale = height * (.5 + ((i * 47) % 13) / 24) / 100
    return <use key={i} href="#pine" transform={`translate(${x + i * gap} ${y + 5 * Math.sin(i)}) scale(${scale})`} />
  })
}

export function Alpine() {
  return <svg className="alpine" viewBox="0 0 850 220" fill="none" aria-hidden="true">
    <defs>
      <linearGradient id="sky" x2="0" y2="1">
        <stop stopColor="#b6dfef"/><stop offset=".75" stopColor="#f8faf5"/>
      </linearGradient>
      <linearGradient id="mist">
        <stop stopColor="#e3f3fb"/><stop offset=".45" stopColor="#e3f3fb" stopOpacity="0"/>
      </linearGradient>
      <g id="pine">
        <path fill="currentColor" d="M-2 0v-9l-20 1 12-18-8 2 12-22-9 4 10-20-6 2 8-20-4 2 7-22 8 23-5-3 9 20-6-2 10 20-8-4 12 22-8-2L23-8 2-9V0Z"/>
        <path fill="#eaf8ff" opacity=".88" d="M0-100-7-78l7-5 4 2zm-2 26-10 15 10-4 6 2zm-1 18-13 15 12-4 7 2zm-1 19-15 14 12-3 6 2zm0 17-18 13 17-4 9 2z"/>
      </g>
    </defs>
    <path fill="url(#sky)" d="M0 0h850v220H0z"/>
    <circle cx="517" cy="73" r="47" fill="#fff6da" opacity=".38"/>
    <circle cx="517" cy="73" r="34" fill="#ffda96"/>
    <path fill="white" opacity=".7" d="M206 60h220l-97-5q-33-20-57 0zm245 27h150l-82-3-18-5zm150-53h192l-89-5q-21-18-45 0z"/>
    <path fill="#a4cce0" d="m0 157 260-61 38 5 79-42 62 41 27-13 45 27 93-72 56 40 88-30 102 41v115H0Z"/>
    <path fill="#f7fcff" d="m291 104 86-45 62 41-54-21 8 12-27-14-27 17 6-9zm226 7 87-69 56 40-50-20 4 9-18-6-22 23 4-12z"/>
    <path fill="#699eba" d="m404 151 108-24 56-35 19 4 69-60 28 20 18 3 73 55 75-29v111H406Z"/>
    <path fill="#e3f4fe" d="m502 137 66-45 19 4 69-60-12 32-27 18 6 2-37 30-7-7-23 12 13-17z"/>
    <path fill="white" d="m579 104 77-68 28 20 18 3 73 55-61-29-17-15-8 4-29-19-7 17-6-5-29 19 9-13z"/>
    <path fill="#497e9f" d="m656 36 30 60-19-18-9 5-21 28 16-39 7-17 29 19 8-4 17 15 44 22 23 28-77-42-3 10-15-7z"/>
    <path fill="#78aec6" d="m95 181 226-75 29 12 53-38 103 62 58-25 36 40 250-53v98H85Z"/>
    <path fill="#edf9ff" d="m343 127 60-47 79 48-54-21 4 10-27-22-27 25 7-15z"/>
    <g color="#74a8b9"><Pines x={225} y={167} count={72} height={44} gap={9}/></g>
    <path fill="#c1e1ef" d="M0 141q144-29 304 10t326 2l220-19v86H0Z"/>
    <g color="#357890"><Pines x={345} y={178} count={13} height={70} gap={12}/><Pines x={671} y={163} count={15} height={84} gap={14}/></g>
    <path fill="#fcfeff" d="M0 202q330-5 515-32t335-12v62H0Z"/>
    <g transform="translate(594 112)">
      <path fill="#94c8dd" d="m8 49 84 7 45-7-57-7z"/>
      <path fill="#fff" opacity=".77" d="M73 14c21-22-38-9-13-29-8 15 44 10 17 29Z"/>
      <path fill="#93452f" d="M68 7h9v21h-9Z"/>
      <path fill="#d67142" d="M5 28 32 4l22 24v23H5Z"/>
      <path fill="#853e2d" d="M54 28h40v20l-40 3Z"/>
      <path fill="#183f5b" d="M-6 31 29 0h46l27 30-50 3L30 10 2 34Z"/>
      <path fill="white" d="M-8 30 26-2h50l27 30-49 1L29 5-5 33Z"/>
      <path fill="#542f2a" d="M21 32h12v19H21Z"/>
      <path fill="#ffe296" d="M25 19h8v7h-8zM38 33h9v10h-9zm23 2h8v9h-8zm18-1h8v9h-8z"/>
    </g>
    <path fill="#b1daed" d="M622 162c-193 31 93 16-115 58h-90c267-45-16-25 205-58Z"/>
    <path fill="#d4ecf7" d="M0 153q215-24 471 67H0zm541 67q218-66 309-42v42Z"/>
    <g color="#205975"><Pines x={258} y={184} count={6} height={100} gap={21}/><Pines x={713} y={190} count={7} height={135} gap={24}/></g>
    <path fill="#f6fbff" d="M12 189q255-46 405 31H0zm584 31q141-56 254-35v35Z"/>
    <g color="#123f57"><use href="#pine" transform="translate(814 209) scale(1.91)"/><use href="#pine" transform="translate(765 210) scale(1.18)"/><use href="#pine" transform="translate(714 213) scale(.67)"/></g>
    <path fill="#cee8f4" d="M631 220q117-35 219-13v13Z"/>
    <path d="m421 44 7 4 7-5m9-11 5 3 5-4m-1 25 5 3 5-4" stroke="#416785" strokeWidth="2" strokeLinecap="round"/>
    <path fill="url(#mist)" d="M0 0h850v220H0Z"/>
  </svg>
}