import { Icon } from "../common/Icon";
import { SourceTag } from "../common/SourceTag";

/** The main HAI principle, always visible at the top of the app. */
export function TransparencyBanner() {
  return (
    <section className="transparency-banner" aria-labelledby="transparency-title">
      <Icon name="eye" size={22} className="transparency-banner__icon" />
      <div>
        <h2 id="transparency-title" className="transparency-banner__title">
          Transparency principle: TRACE shows its work
        </h2>
        <p>
          Every finding shows the exact CV quote and where it is in the file, who wrote each explanation, and what
          could not be verified. TRACE does not rank, score, shortlist or recommend candidates. Decisions stay with
          you.
        </p>
      </div>
    </section>
  );
}

/** Privacy notice. "strong" is used on the upload step. */
export function PrivacyNotice({
  variant = "compact",
  modelLabel,
  ttlMinutes = 60,
}: {
  variant?: "compact" | "strong";
  modelLabel?: string;
  ttlMinutes?: number;
}) {
  if (variant === "compact") {
    return (
      <p className="privacy-compact">
        <Icon name="lock" size={15} /> Prototype for fictional or synthetic CVs only. Do not upload real personal data.
      </p>
    );
  }
  return (
    <section className="privacy-notice" aria-labelledby="privacy-title">
      <Icon name="lock" size={22} className="privacy-notice__icon" />
      <div>
        <h3 id="privacy-title" className="privacy-notice__title">
          Use fictional or synthetic CVs only. Do not upload real personal data.
        </h3>
        <ul>
          <li>TRACE is a course demonstration prototype, not a production hiring system.</li>
          <li>
            Files go only to the TRACE server. The text is extracted there, in memory. TRACE does not save the files
            to disk, and the text is cleared after {ttlMinutes} minutes, when you remove a CV, or when the server
            restarts.
          </li>
          <li>
            When AI is on, the TRACE server sends the extracted text to Google Gemini
            {modelLabel ? ` (${modelLabel})` : ""} for analysis. Your browser never contacts Gemini directly.
          </li>
        </ul>
      </div>
    </section>
  );
}

/** Legend for the four kinds of text on the review screen. */
export function SourceLegend() {
  return (
    <div className="source-legend" aria-label="Who wrote what">
      <span className="source-legend__title">Who wrote what:</span>
      <span>
        <SourceTag kind="cv" /> copied word-for-word from the uploaded file
      </span>
      <span>
        <SourceTag kind="ai" /> written by the Gemini model; may be wrong
      </span>
      <span>
        <SourceTag kind="fallback" /> fixed TRACE wording used when nothing could be verified
      </span>
      <span>
        <SourceTag kind="human" /> your own notes
      </span>
    </div>
  );
}
