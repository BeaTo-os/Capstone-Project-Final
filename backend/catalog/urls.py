from rest_framework.routers import DefaultRouter

from .views import DocumentRequirementViewSet, DocumentTypeViewSet

router = DefaultRouter()
router.register("document-types", DocumentTypeViewSet, basename="document-type")
router.register("document-requirements", DocumentRequirementViewSet, basename="document-requirement")

urlpatterns = router.urls
