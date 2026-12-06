// Small inline SVG icon set (no external icon fonts or CDNs). Icons are decorative:
// every icon is paired with visible text, so they are hidden from assistive technology.

const PATHS = {
  found: "M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm-1.4 13.3-3.6-3.6 1.4-1.4 2.2 2.2 5-5 1.4 1.4-6.4 6.4Z",
  unclear: "M12 2 22 12 12 22 2 12 12 2Zm0 4.2-5.8 5.8 5.8 5.8 5.8-5.8L12 6.2Zm-.9 8.3h1.8v1.8h-1.8v-1.8Zm.9-6.3c1.5 0 2.6 1 2.6 2.3 0 1-.6 1.6-1.3 2l-.4.3v.6h-1.8v-1.1c0-.6.3-1 .8-1.3l.5-.3c.3-.2.4-.4.4-.7 0-.4-.4-.7-.8-.7-.5 0-.9.3-1 .8l-1.7-.5c.3-1.3 1.4-2.4 2.7-2.4Z",
  notFound: "M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm0 2a7.5 7.5 0 0 1 5.9 12.1L7.4 6.1A7.5 7.5 0 0 1 12 4.5ZM4.5 12c0-1.7.6-3.3 1.5-4.5l10.5 10.5A7.5 7.5 0 0 1 4.5 12Z",
  needsReview: "M3 3h18v18H3V3Zm2 2v14h14V5H5Zm7 2.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5ZM7.5 17c.4-2 2.2-3.3 4.5-3.3s4.1 1.3 4.5 3.3h-9Z",
  sparkle: "M12 2l1.9 5.6L19.5 9.5l-5.6 1.9L12 17l-1.9-5.6L4.5 9.5l5.6-1.9L12 2Zm7 12 .9 2.6 2.6.9-2.6.9L19 21l-.9-2.6-2.6-.9 2.6-.9L19 14Z",
  rule: "M4 4h16v4H4V4Zm0 6h16v4H4v-4Zm0 6h10v4H4v-4Z",
  document: "M6 2h8l5 5v15H6V2Zm7 1.5V8h4.5L13 3.5ZM8.5 11h8v1.6h-8V11Zm0 3.5h8v1.6h-8v-1.6Zm0 3.5h5v1.6h-5V18Z",
  pen: "M15.6 3.6a2 2 0 0 1 2.8 0l2 2a2 2 0 0 1 0 2.8L9 19.8 3.5 21l1.2-5.5L15.6 3.6Zm-9.2 12.7-.5 2.3 2.3-.5 9-9-1.8-1.8-9 9Z",
  upload: "M12 3l5 5-1.4 1.4L13 6.8V15h-2V6.8L8.4 9.4 7 8l5-5ZM4 17h2v2h12v-2h2v4H4v-4Z",
  trash: "M9 3h6l1 2h4v2H4V5h4l1-2Zm-3 6h12l-1 12H7L6 9Zm3.5 2v8h1.5v-8H9.5Zm3.5 0v8h1.5v-8H13Z",
  refresh: "M12 4a8 8 0 0 1 7.4 5H17v2h6V5h-2v2.3A10 10 0 1 0 22 12h-2a8 8 0 1 1-8-8Z",
  arrowLeft: "M10 5 3 12l7 7 1.4-1.4L6.8 13H21v-2H6.8l4.6-4.6L10 5Z",
  arrowRight: "M14 5l7 7-7 7-1.4-1.4 4.6-4.6H3v-2h14.2l-4.6-4.6L14 5Z",
  arrowUp: "M12 4l7 7-1.4 1.4L13 7.8V20h-2V7.8l-4.6 4.6L5 11l7-7Z",
  arrowDown: "M12 20l-7-7 1.4-1.4 4.6 4.6V4h2v12.2l4.6-4.6L19 13l-7 7Z",
  plus: "M11 4h2v7h7v2h-7v7h-2v-7H4v-2h7V4Z",
  info: "M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19ZM11 10h2v7h-2v-7Zm0-3.5h2v2h-2v-2Z",
  warning: "M12 2 23 21H1L12 2Zm0 4.2L4.5 19h15L12 6.2ZM11 10h2v5h-2v-5Zm0 6h2v2h-2v-2Z",
  error: "M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm3.5 5.1 1.4 1.4-3.5 3.5 3.5 3.5-1.4 1.4-3.5-3.5-3.5 3.5-1.4-1.4 3.5-3.5-3.5-3.5 1.4-1.4 3.5 3.5 3.5-3.5Z",
  success: "M12 2.5a9.5 9.5 0 1 0 0 19 9.5 9.5 0 0 0 0-19Zm-1.4 13.3-3.6-3.6 1.4-1.4 2.2 2.2 5-5 1.4 1.4-6.4 6.4Z",
  lock: "M7 10V7a5 5 0 0 1 10 0v3h2v12H5V10h2Zm2 0h6V7a3 3 0 0 0-6 0v3Zm2 4v4h2v-4h-2Z",
  eye: "M12 5c5 0 9 4.5 10 7-1 2.5-5 7-10 7S3 14.5 2 12c1-2.5 5-7 10-7Zm0 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm0 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4Z",
  handover: "M8 3a3 3 0 1 1 0 6 3 3 0 0 1 0-6ZM2 17c.4-3.2 2.9-5.5 6-5.5s5.6 2.3 6 5.5H2Zm14.6-9.4L21 12l-4.4 4.4-1.4-1.4 2-2H13v-2h4.2l-2-2 1.4-1.4Z",
  copy: "M8 2h11v14h-2V4H8V2ZM4 6h11v16H4V6Zm2 2v12h7V8H6Z",
  download: "M11 3h2v9.2l3.6-3.6L18 10l-6 6-6-6 1.4-1.4 3.6 3.6V3ZM4 18h16v3H4v-3Z",
  shield: "M12 2l8 3v6c0 5-3.4 9.4-8 11-4.6-1.6-8-6-8-11V5l8-3Zm0 2.1L6 6.4V11c0 3.9 2.5 7.4 6 8.9 3.5-1.5 6-5 6-8.9V6.4l-6-2.3Z",
  server: "M3 4h18v6H3V4Zm2 2v2h14V6H5Zm-2 8h18v6H3v-6Zm2 2v2h14v-2H5Zm1-9h2v1H6V7Zm0 10h2v1H6v-1Z",
  close: "M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12l5.6 5.6-1.4 1.4-5.6-5.6L6.4 19 5 17.6l5.6-5.6L5 6.4 6.4 5Z",
} satisfies Record<string, string>;

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 18, className }: { name: IconName; size?: number; className?: string }) {
  return (
    <svg
      className={className ? `icon ${className}` : "icon"}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="currentColor"
      aria-hidden="true"
      focusable="false"
    >
      <path d={PATHS[name]} fillRule="evenodd" />
    </svg>
  );
}
