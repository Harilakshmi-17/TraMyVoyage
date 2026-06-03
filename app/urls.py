"""
URL configuration for project .

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path

from . import views


urlpatterns = [

    path ('',views.home,name='home'),
    path('about/',views.about,name='about'),
    path('login/',views.login,name='login'),
    path('logout_user/', views.logout_user, name='logout_user'),
    path('ship_owner_register/',views.ship_owner_register,name='ship_owner_register'),

    # ------------------------------------------ ADMIN ------------------------------------------------------------------------------------

    path('admin_home/',views.admin_home,name='admin_home'),
    # path('admin_view_users', views.admin_view_users, name='admin_view_users'),

    path('admin_manage_authority/',views.admin_manage_authority,name='admin_manage_authority'),
    path('admin_update_authority/<int:id>/', views.admin_update_authority, name='admin_update_authority'),
    path('admin_delete_authority/<int:id>/',views.admin_delete_authority,name='admin_delete_authority'),

    path('admin_verify_ship_owners/',views.admin_verify_ship_owners,name='admin_verify_ship_owners'),
    path('admin_approve_ship_owner/<int:id>/',views.admin_approve_ship_owner,name='admin_approve_ship_owner'),
    path('admin_reject_ship_owner/<int:id>/',views.admin_reject_ship_owner,name='admin_reject_ship_owner'),
    path('admin_view_ship_details/<int:id>/',views.admin_view_ship_details,name='admin_view_ship_details'),


    path('admin_view_complaints/',views.admin_view_complaints,name='admin_view_complaints'),
    path('admin_view_detection/',views.admin_view_detection,name='admin_view_detection'),

    # ------------------------------------------ AUTHORITY ------------------------------------------------------------------------------------

    path('authority_home/',views.authority_home,name='authority_home'),

    path('authority_view_ship_owners/',views.authority_view_ship_owners,name='authority_view_ship_owners'),
    path('authority_view_ship_details/<int:id>/',views.authority_view_ship_details,name='authority_view_ship_details'),

   
    path('authority_ship_prediction/', views.authority_ship_prediction, name='authority_ship_prediction'),
    path('get_prediction_stream/', views.get_prediction_stream, name='get_prediction_stream'),
    path('get_prediction_stats/', views.get_prediction_stats, name='get_prediction_stats'),
    path('stop_prediction/', views.stop_prediction, name='stop_prediction'),


    path('authority_complaint/',views.authority_complaint,name='authority_complaint'),
    path('authority_delete_complaint/<int:id>/',views.authority_delete_complaint,name='authority_delete_complaint'),

    # ------------------------------------------ SHIP OWNER ------------------------------------------------------------------------------------

    path('ship_owner_home/',views.ship_owner_home,name='ship_owner_home'),

    path('ship_owner_view_profile/',views.ship_owner_view_profile,name='ship_owner_view_profile'),
    path('ship_owner_update_profile/<int:id>/', views.ship_owner_update_profile, name='ship_owner_update_profile'),

    path('ship_owner_manage_ship/',views.ship_owner_manage_ship,name='ship_owner_manage_ship'),
    path('ship_owner_update_ship/<int:id>/', views.ship_owner_update_ship, name='ship_owner_update_ship'),
    path('ship_owner_delete_ship/<int:id>/',views.ship_owner_delete_ship,name='ship_owner_delete_ship'),

    path('ship_owner_complaint/',views.ship_owner_complaint,name='ship_owner_complaint'),
    path('ship_owner_delete_complaint/<int:id>/',views.ship_owner_delete_complaint,name='ship_owner_delete_complaint'),

]

from django.conf import settings
from django.conf.urls.static import static


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)