from django.urls import path
from . import views

urlpatterns = [
    # Health & keep-alive
    path('health/', views.health_check_view, name='health_check'),
    path('health', views.health_check_view),

    # Public tracking & storefront
    path('', views.track_package_view, name='track_package'),
    path('track/results/', views.package_results_view, name='package_results'),
    path('track/<str:tracking_number>/', views.track_detail_view, name='track_detail'),
    path('track/<str:tracking_number>/waybill/', views.package_waybill_view, name='package_waybill'),
    path('api/track/<str:tracking_number>/', views.api_package_live, name='api_package_live'),

    # Authentication
    path('login/', views.login_view, name='login'),
    path('logout/', views.admin_logout_view, name='logout'),

    # Admin command center
    path('packages/', views.list_packages_view, name='list_packages'),
    path('create-package/', views.create_package, name='create_package'),
    path('packages/<int:package_id>/edit/', views.edit_package, name='edit_package'),
    path('packages/<int:package_id>/delete/', views.delete_package, name='delete_package'),
    path('packages/<int:package_id>/hold/', views.hold_package_view, name='hold_package'),
    path('packages/<int:package_id>/resume/', views.resume_package_view, name='resume_package'),
    path('packages/<int:package_id>/advance/', views.advance_package_view, name='advance_package'),
    path('add-history/<int:package_id>/', views.add_delivery_history, name='add_delivery_history'),
]
