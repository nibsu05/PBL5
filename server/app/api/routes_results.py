"""
API routes: /results — lấy kết quả mới nhất và lịch sử nhận diện.
"""
from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from app.services.result_service import result_service

router = APIRouter()


@router.get("/results/latest", tags=["Results"])
async def get_latest_result():
    """Lấy kết quả nhận diện mới nhất."""
    latest = result_service.get_latest()
    if latest is None:
        return JSONResponse(
            status_code=404,
            content={"message": "No results yet."},
        )
    return latest


@router.get("/results/history", tags=["Results"])
async def get_history(
    limit: int = Query(default=20, ge=1, le=100, description="Số lượng record tối đa")
):
    """Lấy lịch sử nhận diện."""
    history = result_service.get_history(limit=limit)
    return {
        "count": len(history),
        "results": history,
    }


@router.get("/results/stats", tags=["Results"])
async def get_stats():
    """Lấy thống kê tổng hợp theo nhãn."""
    return result_service.get_stats()


@router.delete("/results/clear", tags=["Results"])
async def clear_results():
    """Xóa toàn bộ lịch sử (chỉ dùng để test)."""
    result_service.clear()
    return {"message": "All results cleared."}
