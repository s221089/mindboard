# mindboard/core/factories.py
from .types import Piece, Side, PieceKind, PieceType

def make_piece(uid: int, side: Side, kind: PieceKind) -> Piece:
    ptype = PieceType.A if kind in (PieceKind.A1, PieceKind.A2) else PieceType.G
    return Piece(uid=uid, side=side, ptype=ptype, kind=kind)
