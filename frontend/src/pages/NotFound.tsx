import { Link } from "react-router-dom";

export function NotFound() {
  return (
    <div className="empty empty--page">
      <p className="empty__title">Diese Seite gibt es nicht.</p>
      <Link className="btn btn--primary" to="/">Zu deinen Stellen</Link>
    </div>
  );
}
