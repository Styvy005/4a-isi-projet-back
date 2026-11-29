# Depences partagées par les routes

from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from .database import get_session

# Une route qui demande "session: SessionDep" reçoit une session ouverte
SessionDep = Annotated[Session, Depends(get_session)]
