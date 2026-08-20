from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Recruiter
from app.security import recruiter_id_from_token

bearer = HTTPBearer(auto_error=False)


def current_recruiter(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Recruiter:
    if creds is None:
        raise HTTPException(status_code=401, detail="Not signed in")
    recruiter_id = recruiter_id_from_token(creds.credentials)
    if not recruiter_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    recruiter = db.get(Recruiter, recruiter_id)
    if recruiter is None:
        raise HTTPException(status_code=401, detail="Unknown recruiter")
    return recruiter
