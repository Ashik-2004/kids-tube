/**
 * Renders the Kids.tube Christmas logo into the given container element.
 * Features a red smiling YouTube-Kids-style play button wearing a Santa hat,
 * followed by "Kids" in navy (#1B365D) and ".tube" in red (#E62117).
 * @param {HTMLElement|null} container
 */
export function renderChristmasLogo(container) {
  if (!container) return;

  const svgMarkup = `
    <svg
      class="christmas-logo-svg"
      viewBox="0 0 246 66"
      width="246"
      height="66"
      role="img"
      aria-label="Kids.tube"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="kt-red-grad" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#FF3B30" />
          <stop offset="100%" stop-color="#D91B12" />
        </linearGradient>
        <linearGradient id="kt-hat-grad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#F42C22" />
          <stop offset="100%" stop-color="#C6140C" />
        </linearGradient>
      </defs>

      <!-- Subtle festive snow sparkles -->
      <circle cx="6" cy="20" r="2.2" fill="#FFD13B" />
      <circle cx="71" cy="54" r="2" fill="#4FC3F7" />
      <path d="M68 12 L70 16 L74 17 L70 18 L68 22 L66 18 L62 17 L66 16 Z" fill="#FFD13B" />

      <!-- Red smiling play button body -->
      <g transform="translate(0, 2)">
        <rect x="10" y="18" width="56" height="40" rx="13" fill="url(#kt-red-grad)" />
        <!-- Subtle inner play triangle watermark for instant play-button recognition -->
        <path
          d="M32 25.5 L47.5 34.5 L32 43.5 Z"
          fill="#FFFFFF"
          fill-opacity="0.2"
          stroke="#FFFFFF"
          stroke-opacity="0.22"
          stroke-width="3"
          stroke-linejoin="round"
        />
        <!-- Glossy highlight -->
        <rect x="16" y="21" width="32" height="5" rx="2.5" fill="#FFFFFF" fill-opacity="0.22" />

        <!-- Happy cartoon eyes -->
        <circle cx="28" cy="34" r="4.3" fill="#FFFFFF" />
        <circle cx="48" cy="34" r="4.3" fill="#FFFFFF" />
        <circle cx="29" cy="34.2" r="2.2" fill="#1B365D" />
        <circle cx="49" cy="34.2" r="2.2" fill="#1B365D" />
        <circle cx="29.8" cy="33.1" r="0.8" fill="#FFFFFF" />
        <circle cx="49.8" cy="33.1" r="0.8" fill="#FFFFFF" />

        <!-- Rosy cheeks -->
        <ellipse cx="21.5" cy="40.5" rx="3.2" ry="1.9" fill="#FF8A80" fill-opacity="0.75" />
        <ellipse cx="54.5" cy="40.5" rx="3.2" ry="1.9" fill="#FF8A80" fill-opacity="0.75" />

        <!-- Cheerful smile -->
        <path
          d="M29 42.5 Q38 51.5 47 42.5"
          fill="none"
          stroke="#FFFFFF"
          stroke-width="3.2"
          stroke-linecap="round"
        />
      </g>

      <!-- Santa hat perched on top-left corner -->
      <g transform="translate(2, 0)">
        <!-- Hat crown draping to the left -->
        <path
          d="M15 21 C14 7, 29 2, 43 10 C39 14, 41 18, 46 21 Z"
          fill="url(#kt-hat-grad)"
        />
        <!-- Hat fold tip -->
        <path
          d="M19 13 C12 13, 8 18, 8 24 C12 24, 16 21, 18 18 Z"
          fill="#D31910"
        />
        <!-- Fluffy white brim -->
        <g fill="#FFFFFF" stroke="#E8EEF5" stroke-width="0.9">
          <circle cx="16" cy="21.5" r="5" />
          <circle cx="23.5" cy="20.5" r="5.3" />
          <circle cx="31.5" cy="20.2" r="5.4" />
          <circle cx="39.5" cy="20.6" r="5.2" />
          <circle cx="46" cy="21.5" r="4.6" />
        </g>
        <!-- Fluffy white pom-pom -->
        <circle cx="8" cy="24.5" r="5.2" fill="#FFFFFF" stroke="#E8EEF5" stroke-width="1" />
      </g>

      <!-- Brand wordmark: Kids in navy (#1B365D) + .tube in red (#E62117) -->
      <text
        x="76"
        y="46"
        font-family="'Arial Rounded MT Bold', 'Trebuchet MS', 'Segoe UI', system-ui, sans-serif"
        font-size="31"
        font-weight="800"
        letter-spacing="-0.6"
      >
        <tspan fill="#1B365D">Kids</tspan><tspan fill="#E62117">.tube</tspan>
      </text>
    </svg>
  `.trim();

  container.innerHTML = svgMarkup;
}
