import React from "react";
import { useAuth0 } from "@auth0/auth0-react";
import { PinGlyph } from "./Icons.jsx";

const AUTH_ENABLED = (import.meta.env.VITE_AUTH_ENABLED ?? "true") !== "false";

function PreferenceRow({ label, value }) {
  if (!value) return null;
  return (
    <div className="pref-row">
      <span className="pref-label">{label}</span>
      <span className="pref-value">{value}</span>
    </div>
  );
}

export default function Sidebar({ sessionId, onNewSession, sessionState }) {
  // AUTH_ENABLED is a build-time env constant — it never changes across
  // renders of this component, so this conditional hook call is safe in
  // practice even though it's not statically provable to the hooks linter.
  // eslint-disable-next-line react-hooks/rules-of-hooks
  const auth = AUTH_ENABLED ? useAuth0() : null;

  const s = sessionState || {};
  const hasPrefs =
    s.budget ||
    (s.preferred_localities && s.preferred_localities.length) ||
    s.commute ||
    s.family_size ||
    (s.must_have_amenities && s.must_have_amenities.length) ||
    (s.liked_homes && s.liked_homes.length) ||
    (s.rejected_homes && s.rejected_homes.length);

  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">
          <PinGlyph size={22} color="var(--marigold)" />
        </span>
        <div>
          <div className="brand-name">EstateMind</div>
          <div className="brand-tagline">find your next address</div>
        </div>
      </div>

      <div className="session-block">
        <div className="session-id">
          session <span className="mono">{sessionId.slice(0, 8)}</span>
        </div>
        <button className="btn btn-ghost btn-full" onClick={onNewSession}>
          + New session
        </button>
      </div>

      <div className="prefs-block">
        <div className="section-label">Known preferences</div>
        {hasPrefs ? (
          <div className="prefs-list">
            <PreferenceRow
              label="Budget"
              value={s.budget ? `₹${Number(s.budget).toLocaleString("en-IN")}` : null}
            />
            <PreferenceRow
              label="Localities"
              value={s.preferred_localities?.length ? s.preferred_localities.join(", ") : null}
            />
            <PreferenceRow label="Commute" value={s.commute} />
            <PreferenceRow label="Family size" value={s.family_size} />
            <PreferenceRow
              label="Must-haves"
              value={s.must_have_amenities?.length ? s.must_have_amenities.join(", ") : null}
            />
            <PreferenceRow
              label="Liked"
              value={s.liked_homes?.length ? s.liked_homes.join(", ") : null}
            />
            <PreferenceRow
              label="Rejected"
              value={s.rejected_homes?.length ? s.rejected_homes.join(", ") : null}
            />
          </div>
        ) : (
          <p className="empty-hint">Nothing captured yet — just start chatting.</p>
        )}
      </div>

      <div className="sidebar-footer">
        {AUTH_ENABLED && auth?.isAuthenticated && (
          <>
            <div className="user-chip">{auth.user?.name || auth.user?.email || "Signed in"}</div>
            <button
              className="btn btn-ghost btn-full"
              onClick={() => auth.logout({ logoutParams: { returnTo: window.location.origin } })}
            >
              Log out
            </button>
          </>
        )}
      </div>
    </aside>
  );
}
