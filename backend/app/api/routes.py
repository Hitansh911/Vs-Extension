from fastapi import APIRouter
from app.api.endpoints import router as endpoints_router
from app.api.visualization import router as visualization_router

router = APIRouter()
router.include_router(endpoints_router)

# ✅ This overwrites the basic /code/visualize from endpoints.py
# with the full AST-based simulation version from visualization.py
router.include_router(visualization_router, prefix="/code")