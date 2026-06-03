from django.shortcuts import render
from django.contrib.auth import authenticate
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib import messages
from django.contrib.auth.models import User, Group
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache, cache_control
import numpy as np




from app.models import *

# Create your views here.
@never_cache
def home(request):
    return render(request, 'home.html')


@never_cache
def about(request):
    return render(request, 'about.html')



@login_required(login_url='login')
@never_cache
def logout_user(request):
    logout(request)              # Django logout
    request.session.flush()      # Clear session
    messages.success(request, "Logged out successfully.")
    return redirect('login')     # Redirect to login page




@csrf_exempt
@never_cache
def login(request):
    if request.method == "POST":
        uname = request.POST['uname']
        password = request.POST['password']
        user = authenticate(request, username=uname, password=password)
        print("USER : ", user)

        if user is not None:
            auth_login(request, user)
            request.session['user_id'] = user.id  # Auth user ID

            if user.groups.filter(name='Authority').exists():
                # Authority has priority
                authority = Authority.objects.get(USER=user)
                request.session['authority'] = authority.id
                return redirect('authority_home')
                

            elif user.groups.filter(name='Ship_owner').exists():
                ship_owners = Ship_Owner.objects.get(USER=user)
                request.session['ship_owner'] = ship_owners.id

                if ship_owners.approval_status == 'Approved':
                    auth_login(request, user)
                    return redirect('ship_owner_home')
                else:
                    messages.error(request, 'Your registration is pending approval.')
                    return redirect('login')
                
                return render(request, 'ship_owner_home.html', {'user': user, 'group': 'Ship_owner'})
            
            elif user.groups.filter(name='Admin').exists():
                return redirect('admin_home')

            else:
                messages.error(request, 'Invalid username or password')
                return redirect('login')
                # return render(request, 'home.html', {'user': user, 'group': 'other'})
        else:
            messages.error(request, 'Username or password incorrect')
    return render(request, 'login.html')






@never_cache
@csrf_exempt
def ship_owner_register(request):
    if request.method == "POST":
        fname=request.POST['fname']
        lname=request.POST['lname']
        email=request.POST['email']
        phone=request.POST['phone']
        address=request.POST['address']
        proof=request.FILES['proof']
        username=request.POST['username']
        password=request.POST['password']
       
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return redirect('ship_owner_register')

        # Create user using Django's auth system
        user = User.objects.create_user(username=username, password=password, email=email)
        user.save()

        try:
            group = Group.objects.get(name='Ship_owner')
        except Group.DosNotExist:
            group = Group.objects.create(name='Ship_owner')
        user.groups.add(group)

        # Create care center profile
        Ship_Owner.objects.create(
            USER=user,
            first_name=fname,
            last_name=lname,
            email=email,
            phone=phone,
            address=address,
            proof=proof,
            approval_status='Pending',
        )

        messages.success(request, 'Registration Completed. Please wait for the approval.')

    return render(request, 'ship_owner_register.html')





# ------------------------------------------ ADMIN ------------------------------------------------------------------------------------



# @csrf_exempt
# @never_cache
# @cache_control(no_cache=True, must_revalidate=True, no_store=True)
#
# @login_required(login_url='login')
# @never_cache
# def admin_home(request):
#     a = Authority.objects.count()
#     b = Ship_Owner.objects.filter(approval_status='Approved').count()
#     c = Complaint.objects.filter(reply='Pending').count()
#     d = Ship_Details.objects.count()
#
#
#     return render(request, 'admin_home.html',{'a':a, 'b':b, 'c':c, 'd':d})



from django.contrib.auth.models import User

@login_required(login_url='login')
@never_cache
def admin_home(request):
    a = Authority.objects.count()
    b = Ship_Owner.objects.filter(approval_status='Approved').count()
    c = Complaint.objects.filter(reply='Pending').count()
    d = Ship_Details.objects.count()
    users = User.objects.all().order_by('-date_joined')  # ← add this

    return render(request, 'admin_home.html', {'a': a, 'b': b, 'c': c, 'd': d, 'users': users})




@login_required(login_url='login')
@never_cache
def admin_verify_ship_owners(request):
    a=Ship_Owner.objects.all()

    return render(request, 'admin_verify_ship_owners.html', {'a': a})




def admin_approve_ship_owner(request,id):
    a=Ship_Owner.objects.get(id=id)
    a.approval_status="Approved"
    a.save()
    messages.success(request, 'Ship Owner Approved.')
    return redirect('admin_verify_ship_owners')


def admin_reject_ship_owner(request,id):
    a=Ship_Owner.objects.get(id=id)
    a.approval_status="Rejected"
    a.save()
    messages.success(request, 'Ship Owner Rejected.')
    return redirect('admin_verify_ship_owners')


@login_required(login_url='login')
@never_cache
def admin_view_ship_details(request,id):
    a=Ship_Details.objects.filter(SHIP_OWNER = id)

    return render(request, 'admin_view_ship_details.html', {'a': a})




@login_required(login_url='login')
@never_cache
@csrf_exempt
def admin_manage_authority(request):
    if request.method == "POST":
        fname=request.POST['fname']
        lname=request.POST['lname']
        email=request.POST['email']
        phone=request.POST['phone']
        place=request.POST['place']
        dep=request.POST['dep']
        username=request.POST['username']
        password=request.POST['password']
       
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return redirect('admin_manage_authority')

        # Create user using Django's auth system
        user = User.objects.create_user(username=username, password=password, email=email)
        user.save()

        try:
            group = Group.objects.get(name='Authority')
        except Group.DosNotExist:
            group = Group.objects.create(name='Authority')
        user.groups.add(group)

        # Create care center profile
        Authority.objects.create(
            USER=user,
            first_name=fname,
            last_name=lname,
            email=email,
            phone=phone,
            place=place,
            department=dep,
        )

        messages.success(request, 'Authority Registration Completed.')
    a = Authority.objects.all()

    return render(request, 'admin_manage_authority.html', {'a': a})



@login_required(login_url='login')
@never_cache
@csrf_exempt
def admin_update_authority(request,id):
    a = Authority.objects.get(id=id)

    if request.method == "POST":
        fname=request.POST['fname']
        lname=request.POST['lname']
        email=request.POST['email']
        phone=request.POST['phone']
        place=request.POST['place']
        dep=request.POST['dep']
       
        # Create care center profile
        
        a.first_name=fname
        a.last_name=lname
        a.email=email
        a.phone=phone
        a.place=place
        a.department=dep

        a.save()
        

        messages.success(request, 'Authority details updated')
        return redirect('admin_manage_authority')


    return render(request, 'admin_update_authority.html', {'a': a})




@login_required(login_url='login')
@never_cache
def admin_delete_authority(request,id):
    a=Authority.objects.get(id=id)
    a.delete()
      
    messages.success(request, 'Authority Deleted.')

    return redirect('admin_manage_authority')




#
# from datetime import date
# @login_required(login_url='login')
# @never_cache
# @csrf_exempt
# def admin_view_complaints(request):
#     a=Complaint.objects.all()
#
#     if request.method == "POST":
#         id = request.POST['id']
#         reply = request.POST['reply']
#
#         b = Complaint.objects.get(id=id)
#         b.reply = reply
#         b.save()
#         messages.success(request, 'Reply Sent.')
#
#     return render(request, 'admin_view_complaints.html',{'a': a})
#








from datetime import date
from django.core.mail import send_mail
from django.conf import settings

@login_required(login_url='login')
@never_cache
@csrf_exempt
def admin_view_complaints(request):
    a = Complaint.objects.all()
    if request.method == "POST":
        id = request.POST['id']
        reply = request.POST['reply']
        b = Complaint.objects.get(id=id)
        b.reply = reply
        b.save()

        # Send email to the user who filed the complaint
        user_email = b.USER.email
        user_name = b.USER.username
        if user_email:
            send_mail(
                subject=f'Admin Reply: {b.title}',
                message=f'''Dear {user_name},

The admin has responded to your complaint titled "{b.title}".

Your complaint:
{b.description}

Admin's reply:
{reply}

If you have further concerns, feel free to submit a new complaint.

Regards,
TrackMyVoyage Admin Team''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user_email],
                fail_silently=False,
            )

        messages.success(request, 'Reply sent and email notification delivered.')
    return render(request, 'admin_view_complaints.html', {'a': a})


# ------------------------------------------ AUTHORITY ------------------------------------------------------------------------------------



# @csrf_exempt
@login_required(login_url='login')
@never_cache
def authority_home(request):
    return render(request, 'authority_home.html')




@login_required(login_url='login')
@never_cache
def authority_view_ship_owners(request):
    a=Ship_Owner.objects.filter(approval_status = 'approved')

    return render(request, 'authority_view_ship_owners.html', {'a': a})


@login_required(login_url='login')
@never_cache
def authority_view_ship_details(request,id):
    a=Ship_Details.objects.filter(SHIP_OWNER = id)

    return render(request, 'authority_view_ship_details.html', {'a': a})


from datetime import date
@login_required(login_url='login')
@never_cache
@csrf_exempt
def authority_complaint(request):
    if request.method == "POST":
        title = request.POST['title']
        description = request.POST['desc']

        Complaint.objects.create(
            USER=request.user,
            title=title,
            description=description,
            reply='pending',
            date=date.today(),
        )

        messages.success(request, 'Complaint sent successfully')

    a=Complaint.objects.filter(USER = request.session['user_id'])

    return render(request, 'authority_complaint.html',{'a': a})



@login_required(login_url='login')
@never_cache
def authority_delete_complaint(request,id):
    a=Complaint.objects.get(id=id)
    a.delete()
      
    messages.success(request, 'Complaint Deleted.')

    return redirect('authority_complaint')


# ------------------------------------------ SHIP OWNER ------------------------------------------------------------------------------------





# @csrf_exempt
def ship_owner_home(request):
    return render(request, 'ship_owner_home.html')




@login_required(login_url='login')
@never_cache
def ship_owner_view_profile(request):
    a=Ship_Owner.objects.get(id=request.session['ship_owner'])

    return render(request, 'ship_owner_view_profile.html', {'a': a})




@login_required(login_url='login')
@never_cache
@csrf_exempt
def ship_owner_update_profile(request,id):
    a = Ship_Owner.objects.get(id=id)

    if request.method == "POST":
        fname=request.POST['fname']
        lname=request.POST['lname']
        email=request.POST['email']
        phone=request.POST['phone']
        address=request.POST['address']
     
        a.first_name=fname
        a.last_name=lname
        a.email=email
        a.phone=phone
        a.address=address
        

        if 'proof' in request.FILES:
            a.proof = request.FILES['proof']


        a.save()
        

        messages.success(request, 'profile updated')
        return redirect('ship_owner_view_profile')


    return render(request, 'ship_owner_update_profile.html', {'a': a})



@login_required(login_url='login')
@never_cache
@csrf_exempt
def ship_owner_manage_ship(request):
    if request.method == "POST":
        name=request.POST['name']
        type=request.POST['type']
        regno=request.POST['regno']
        len=request.POST['len']
        wid=request.POST['wid']
        byear=request.POST['byear']
        eng_type=request.POST['eng_type']
        image=request.FILES['image']
        insurance=request.FILES['insurance']
        certificate=request.FILES['certificate']


        if Ship_Details.objects.filter(registration_no=regno).exists():
            messages.error(request, 'Registration number already exists.')
        else:
            Ship_Details.objects.create(
                ship_name=name,
                type=type,
                registration_no=regno,
                length=len,
                width=wid,
                built_year=byear,
                engine_type=eng_type,
                image=image,
                insurance_file=insurance,
                certificate_file=certificate,
                SHIP_OWNER_id=request.session['ship_owner'],
            )
            messages.success(request, 'Ship Details Added Successfully.')

    a = Ship_Details.objects.filter(SHIP_OWNER_id=request.session['ship_owner'])

    return render(request, 'ship_owner_manage_ship.html', {'a': a})



@login_required(login_url='login')
@never_cache
@csrf_exempt
def ship_owner_update_ship(request,id):
    a = Ship_Details.objects.get(id=id)

    if request.method == "POST":
        name=request.POST['name']
        type=request.POST['type']
        regno=request.POST['regno']
        len=request.POST['len']
        wid=request.POST['wid']
        byear=request.POST['byear']
        eng_type=request.POST['eng_type']     

        if Ship_Details.objects.filter(registration_no=regno).exclude(id=id).exists():
            messages.error(request, 'Registration number already exists.')
            return redirect('ship_owner_update_ship', id=id)  
     
        a.ship_name=name
        a.type=type
        a.registration_no=regno
        a.length=len
        a.width=wid
        a.built_year=byear
        a.engine_type=eng_type

        if 'image' in request.FILES:
            a.image = request.FILES['image']

        if 'insurance' in request.FILES:
            a.insurance_file = request.FILES['insurance']

        if 'certificate' in request.FILES:
            a.certificate_file = request.FILES['certificate']

        a.save()
        

        messages.success(request, 'Ship details updated')
        return redirect('ship_owner_manage_ship')


    return render(request, 'ship_owner_update_ship.html', {'a': a})




@login_required(login_url='login')
@never_cache
def ship_owner_delete_ship(request,id):
    a=Ship_Details.objects.get(id=id)
    a.delete()
      
    messages.success(request, 'Ship details Deleted.')

    return redirect('ship_owner_manage_ship')




from datetime import date
@login_required(login_url='login')
@never_cache
@csrf_exempt
def ship_owner_complaint(request):
    if request.method == "POST":
        title = request.POST['title']
        description = request.POST['desc']

        Complaint.objects.create(
            USER=request.user,
            title=title,
            description=description,
            reply='pending',
            date=date.today(),
        )

        messages.success(request, 'Complaint sent successfully')

    a=Complaint.objects.filter(USER = request.session['user_id'])

    return render(request, 'ship_owner_complaint.html',{'a': a})



@login_required(login_url='login')
@never_cache
def ship_owner_delete_complaint(request,id):
    a=Complaint.objects.get(id=id)
    a.delete()
      
    messages.success(request, 'Complaint Deleted.')

    return redirect('ship_owner_complaint')


@login_required(login_url='login')
@never_cache
def admin_view_detection(request):
    a=Detection.objects.all().order_by('-id')

    return render(request, 'admin_view_detection.html', {'a': a})


########################################## PREDICTION #######################################################


########################################## PREDICTION #######################################################


import os
import cv2
import time
import json
import threading
import queue
from concurrent.futures import ThreadPoolExecutor
from django.shortcuts import render
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import StreamingHttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import numpy as np

# Import predictor functions
from .prediction4 import (
    create_predictor,
    validate_video_file,
    get_video_info,
    get_default_model_path
)

# Import Detection model
from .models import Detection

# Load model path with higher confidence threshold for better accuracy
model_path = get_default_model_path()
predictor = create_predictor(model_path=model_path, confidence=0.6)

# Global variables to store current video info and statistics
current_video_path = None
current_stats = {
    'total_ships': 0,
    'total_persons': 0,
    'ship_types': {},
    'current_ship_types': {},
    'current_frame': 0,
    'total_frames': 0,
    'fps': 0,
    'current_ships': 0,
    'current_persons': 0,
    'processing': False,
    'progress_percentage': 0,
    'video_name': '',
    'avg_inference_time': 0,
    'processed_frames': 0,
    'skipped_frames': 0,
    'border_violations': 0,
    'border_alert': None,
    'border_enabled': False,
    'border_orientation': 'horizontal'
}

# Global control variables
processing_active = False
processing_thread = None
frame_buffer = queue.Queue(maxsize=10)

# Global variable to store current user for DB saving
current_user = None

# Cooldown tracker: { ship_type: last_saved_timestamp }
detection_cooldown = {}


def convert_numpy_types(obj):
    """Convert NumPy types to native Python types for JSON serialization"""
    if isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    return obj


@login_required(login_url='login')
@never_cache
def authority_ship_prediction(request):
    """
    Enhanced video upload handler with horizontal and vertical border alert system
    """
    global current_video_path, current_stats, processing_active, current_user

    if request.method == 'POST' and request.FILES.get('video'):
        video_file = request.FILES['video']

        # Stop any existing processing
        stop_processing()

        # Store current user for DB saving
        current_user = request.user

        # Reset cooldown tracker for new video
        detection_cooldown.clear()

        # Get enhanced border settings from request
        border_enabled = request.POST.get('border_enabled', 'false').lower() == 'true'
        border_orientation = request.POST.get('border_orientation', 'horizontal')
        border_position = float(request.POST.get('border_position', 50))
        alert_sensitivity = float(request.POST.get('alert_sensitivity', 30))

        # Validate orientation
        if border_orientation not in ['horizontal', 'vertical']:
            border_orientation = 'horizontal'

        # Update predictor with enhanced border settings
        predictor.update_border_settings(
            enabled=border_enabled,
            orientation=border_orientation,
            position=border_position,
            sensitivity=alert_sensitivity
        )

        # Reset statistics with enhanced border info
        current_stats = {
            'total_ships': 0,
            'total_persons': 0,
            'ship_types': {},
            'current_ship_types': {},
            'current_frame': 0,
            'total_frames': 0,
            'fps': 0,
            'current_ships': 0,
            'current_persons': 0,
            'processing': True,
            'progress_percentage': 0,
            'video_name': video_file.name,
            'avg_inference_time': 0,
            'processed_frames': 0,
            'skipped_frames': 0,
            'border_violations': 0,
            'border_alert': None,
            'border_enabled': border_enabled,
            'border_orientation': border_orientation
        }

        # Reset predictor statistics
        predictor.reset_statistics()

        # Save video to media/uploads
        upload_dir = os.path.join(settings.MEDIA_ROOT, "uploads")
        os.makedirs(upload_dir, exist_ok=True)

        fs = FileSystemStorage(location=upload_dir)
        filename = fs.save(video_file.name, video_file)
        file_path = fs.path(filename)

        # Validate video file
        valid, msg = validate_video_file(file_path)
        if not valid:
            return JsonResponse({"success": False, "error": msg})

        # Get video info
        video_info = get_video_info(file_path)
        if video_info:
            current_stats['total_frames'] = video_info['total_frames']

        # Store the current video path
        current_video_path = file_path
        processing_active = True

        return JsonResponse({
            "success": True,
            "message": "Video uploaded successfully",
            "border_enabled": border_enabled,
            "border_orientation": border_orientation,
            "border_position": border_position,
            "alert_sensitivity": alert_sensitivity
        })

    return render(request, 'authority_ship_prediction.html')


@csrf_exempt
@login_required(login_url='login')
def update_border_settings(request):
    """
    Enhanced API endpoint to update border settings with orientation support
    """
    global predictor, current_stats

    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            border_enabled = data.get('border_enabled', False)
            border_orientation = data.get('border_orientation', 'horizontal')
            border_position = float(data.get('border_position', 50))
            alert_sensitivity = float(data.get('alert_sensitivity', 30))

            # Validate orientation
            if border_orientation not in ['horizontal', 'vertical']:
                border_orientation = 'horizontal'

            # Update predictor settings with orientation
            predictor.update_border_settings(
                enabled=border_enabled,
                orientation=border_orientation,
                position=border_position,
                sensitivity=alert_sensitivity
            )

            # Update global stats
            current_stats['border_enabled'] = border_enabled
            current_stats['border_orientation'] = border_orientation

            return JsonResponse({
                "success": True,
                "message": "Border settings updated",
                "settings": {
                    "border_enabled": border_enabled,
                    "border_orientation": border_orientation,
                    "border_position": border_position,
                    "alert_sensitivity": alert_sensitivity
                }
            })

        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})

    return JsonResponse({"success": False, "error": "Invalid request method"})


@login_required(login_url='login')
@never_cache
def get_prediction_stream(request):
    """
    Enhanced video stream with horizontal and vertical border support
    """
    global current_video_path, processing_active

    if current_video_path and os.path.exists(current_video_path) and processing_active:
        return StreamingHttpResponse(
            generate_predictions_with_enhanced_borders(current_video_path),
            content_type="multipart/x-mixed-replace; boundary=frame"
        )
    else:
        # Return a blank frame if no video is being processed
        error_frame = create_blank_frame()
        _, jpeg = cv2.imencode('.jpg', error_frame)
        return StreamingHttpResponse(
            iter([b'--frame\r\n'
                  b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n']),
            content_type="multipart/x-mixed-replace; boundary=frame"
        )


@login_required(login_url='login')
@never_cache
def get_prediction_stats(request):
    """
    Enhanced API endpoint with horizontal/vertical border statistics
    """
    global current_stats

    # Convert any NumPy types to native Python types
    cleaned_stats = convert_numpy_types(current_stats.copy())

    return JsonResponse(cleaned_stats)


@csrf_exempt
@login_required(login_url='login')
def stop_prediction(request):
    """
    API endpoint to stop current prediction
    """
    global processing_active, current_stats

    if request.method == 'POST':
        stop_processing()
        return JsonResponse({"success": True, "message": "Prediction stopped"})

    return JsonResponse({"success": False, "error": "Invalid request method"})


def stop_processing():
    """
    Helper function to stop processing
    """
    global processing_active, current_stats, current_video_path

    processing_active = False
    current_stats['processing'] = False
    current_video_path = None

    # Clear frame buffer
    while not frame_buffer.empty():
        try:
            frame_buffer.get_nowait()
        except queue.Empty:
            break


def generate_predictions_with_enhanced_borders(file_path):
    """
    Enhanced frame processing with flexible horizontal/vertical border alert system
    """
    global current_stats, processing_active, current_user

    cap = cv2.VideoCapture(file_path)

    if not cap.isOpened():
        error_frame = create_error_frame("Could not open video file")
        _, jpeg = cv2.imencode('.jpg', error_frame)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
        return

    # Optimize video capture settings
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    original_fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = 0
    processed_count = 0

    # Performance tracking
    inference_times = []
    fps_counter = 0
    fps_start_time = time.time()

    # Frame processing optimization
    target_width = 800
    jpeg_quality = 80

    try:
        while cap.isOpened() and processing_active:
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1
            start_time = time.time()

            try:
                # Use enhanced frame processing with flexible border checking
                ships, persons, violations = predictor.process_frame_optimized(frame)

                # Track if this frame was actually processed
                is_processed_frame = frame_count % predictor.frame_skip == 0
                if is_processed_frame:
                    processed_count += 1
                else:
                    current_stats['skipped_frames'] = int(current_stats.get('skipped_frames', 0) + 1)

                # Update statistics - CONVERT ALL VALUES TO NATIVE PYTHON TYPES
                current_stats['current_frame'] = int(frame_count)
                current_stats['total_frames'] = int(total_frames)
                current_stats['current_ships'] = int(len(ships))
                current_stats['current_persons'] = int(len(persons))
                current_stats['progress_percentage'] = float(
                    round((frame_count / total_frames) * 100, 1)) if total_frames > 0 else 0.0
                current_stats['processed_frames'] = int(processed_count)
                current_stats['border_violations'] = int(predictor.border_violations)
                current_stats['border_orientation'] = str(predictor.border_orientation)

                # Enhanced border violation handling with orientation info
                if violations:
                    # Set alert data for the most recent violation with enhanced details
                    latest_violation = violations[-1]
                    current_stats['border_alert'] = {
                        'ship_type': str(latest_violation['ship_type']),
                        'violation_type': str(latest_violation['violation_type']),
                        'orientation': str(latest_violation.get('orientation', predictor.border_orientation)),
                        'distance': float(latest_violation['distance']),
                        'confidence': float(latest_violation['confidence']),
                        'border_position': float(latest_violation.get('border_position', predictor.border_position))
                    }

                    # Save violation detection to DB
                    try:
                        import io
                        from django.core.files.base import ContentFile

                        now = time.time()
                        ship_key = str(latest_violation['ship_type'])

                        # Only save if this ship_type hasn't been saved in the last 5 seconds
                        last_saved = detection_cooldown.get(ship_key, 0)
                        if now - last_saved >= 5.0:
                            detection_cooldown[ship_key] = now

                            # Encode current frame as JPEG image
                            _, frame_jpeg = cv2.imencode('.jpg', frame)
                            frame_bytes = ContentFile(frame_jpeg.tobytes())
                            frame_filename = f"detection_{ship_key}_{int(frame_count)}_{int(now)}.jpg"

                            detection = Detection(
                                video_name=current_stats.get('video_name', ''),
                                detected_by=current_user,
                                ship_type=ship_key,
                                confidence=float(latest_violation['confidence']),
                                persons_detected=int(len(persons)),
                                border_violation=True,
                                violation_type=str(latest_violation['violation_type']),
                                border_orientation=str(
                                    latest_violation.get('orientation', predictor.border_orientation)),
                                frame_number=int(frame_count),
                            )
                            detection.frame_image.save(frame_filename, frame_bytes, save=False)
                            detection.save()

                    except Exception as e:
                        pass

                else:
                    current_stats['border_alert'] = None

                # Count ship types in current frame
                current_frame_ship_types = {}
                for ship in ships:
                    ship_type = str(ship.get('ship_type', 'Unknown'))
                    current_frame_ship_types[ship_type] = int(current_frame_ship_types.get(ship_type, 0) + 1)

                # Update current frame ship types
                current_stats['current_ship_types'] = current_frame_ship_types.copy()

                # Update cumulative ship types (only for processed frames)
                if is_processed_frame:
                    for ship_type, count in current_frame_ship_types.items():
                        if ship_type not in current_stats['ship_types']:
                            current_stats['ship_types'][ship_type] = 0
                        current_stats['ship_types'][ship_type] = int(current_stats['ship_types'][ship_type] + count)

                    # Update cumulative totals
                    current_stats['total_ships'] = int(current_stats.get('total_ships', 0) + len(ships))
                    current_stats['total_persons'] = int(current_stats.get('total_persons', 0) + len(persons))

                # Draw detections with enhanced visualization for both orientations
                frame = predictor.draw_detections_enhanced(frame, ships, persons, violations)

                # Add comprehensive stats overlay with orientation info
                inference_time = time.time() - start_time
                inference_times.append(inference_time)

                # Keep only last 30 inference times for average
                if len(inference_times) > 30:
                    inference_times.pop(0)

                current_stats['avg_inference_time'] = float(
                    round(sum(inference_times) / len(inference_times) * 1000, 1))

                frame = predictor.add_statistics_overlay(frame, ships, persons, violations,
                                                         inference_time, frame_count, total_frames)

            except Exception as e:
                # Draw error on frame but continue processing
                cv2.putText(frame, f"Detection Error: {str(e)[:50]}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            # Calculate and update FPS
            fps_counter += 1
            if fps_counter % 30 == 0:  # Update FPS every 30 frames
                fps_end_time = time.time()
                current_stats['fps'] = float(round(30 / (fps_end_time - fps_start_time), 1))
                fps_start_time = fps_end_time

            # Optimize frame for streaming
            frame = optimize_frame_for_streaming(frame, target_width)

            # Encode with optimized settings
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
            success, jpeg = cv2.imencode('.jpg', frame, encode_param)

            if success:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')

            # Dynamic sleep based on original video FPS
            if original_fps > 0:
                sleep_time = max(0.01, 1.0 / original_fps - inference_time)
                time.sleep(sleep_time)

    except Exception as e:
        error_frame = create_error_frame(f"Streaming error: {str(e)}")
        _, jpeg = cv2.imencode('.jpg', error_frame)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')

    finally:
        cap.release()
        current_stats['processing'] = False
        processing_active = False


def optimize_frame_for_streaming(frame, target_width=800):
    """
    Optimize frame size for better streaming performance
    """
    try:
        height, width = frame.shape[:2]

        # Resize if frame is too large
        if width > target_width:
            scale = target_width / width
            new_width = target_width
            new_height = int(height * scale)
            frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)

        return frame
    except Exception as e:
        return frame


def create_error_frame(message):
    """Create an error frame with message"""
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(frame, "ERROR", (280, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)

    # Split long messages into multiple lines
    words = message.split()
    lines = []
    current_line = ""

    for word in words:
        if len(current_line + " " + word) < 60:
            current_line += " " + word if current_line else word
        else:
            lines.append(current_line)
            current_line = word

    if current_line:
        lines.append(current_line)

    y_start = 280
    for i, line in enumerate(lines[:3]):  # Max 3 lines
        cv2.putText(frame, line, (20, y_start + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    return frame


def create_blank_frame():
    """Create a blank frame with enhanced message"""
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.putText(frame, "No Video Processing", (160, 200),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    cv2.putText(frame, "Upload a video to start detection", (120, 240),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)

    # Add enhanced border instructions
    cv2.putText(frame, "Configure horizontal or vertical border above", (90, 280),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
    cv2.putText(frame, "Alt+H: Horizontal | Alt+V: Vertical", (130, 300),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)

    return frame

###################################################################################################################


#
#
#
#
# import os
# import cv2
# import time
# import json
# import threading
# import queue
# from concurrent.futures import ThreadPoolExecutor
# from django.shortcuts import render
# from django.conf import settings
# from django.core.files.storage import FileSystemStorage
# from django.http import StreamingHttpResponse, JsonResponse
# from django.views.decorators.cache import never_cache
# from django.contrib.auth.decorators import login_required
# from django.views.decorators.csrf import csrf_exempt
# import numpy as np
#
# # Import predictor functions
# from .prediction4 import (
#     create_predictor,
#     validate_video_file,
#     get_video_info,
#     get_default_model_path
# )
#
# # Load model path with higher confidence threshold for better accuracy
# model_path = get_default_model_path()
# predictor = create_predictor(model_path=model_path, confidence=0.6)
#
# # Global variables to store current video info and statistics
# current_video_path = None
# current_stats = {
#     'total_ships': 0,
#     'total_persons': 0,
#     'ship_types': {},
#     'current_ship_types': {},
#     'current_frame': 0,
#     'total_frames': 0,
#     'fps': 0,
#     'current_ships': 0,
#     'current_persons': 0,
#     'processing': False,
#     'progress_percentage': 0,
#     'video_name': '',
#     'avg_inference_time': 0,
#     'processed_frames': 0,
#     'skipped_frames': 0,
#     'border_violations': 0,
#     'border_alert': None,
#     'border_enabled': False,
#     'border_orientation': 'horizontal'
# }
#
# # Global control variables
# processing_active = False
# processing_thread = None
# frame_buffer = queue.Queue(maxsize=10)
#
# def convert_numpy_types(obj):
#     """Convert NumPy types to native Python types for JSON serialization"""
#     if isinstance(obj, dict):
#         return {key: convert_numpy_types(value) for key, value in obj.items()}
#     elif isinstance(obj, list):
#         return [convert_numpy_types(item) for item in obj]
#     elif isinstance(obj, np.integer):
#         return int(obj)
#     elif isinstance(obj, np.floating):
#         return float(obj)
#     elif isinstance(obj, np.ndarray):
#         return obj.tolist()
#     elif isinstance(obj, (np.bool_, bool)):
#         return bool(obj)
#     return obj
#
# @login_required(login_url='login')
# @never_cache
# def authority_ship_prediction(request):
#     """
#     Enhanced video upload handler with horizontal and vertical border alert system
#     """
#     global current_video_path, current_stats, processing_active
#
#     if request.method == 'POST' and request.FILES.get('video'):
#         video_file = request.FILES['video']
#
#         # Stop any existing processing
#         stop_processing()
#
#         # Get enhanced border settings from request
#         border_enabled = request.POST.get('border_enabled', 'false').lower() == 'true'
#         border_orientation = request.POST.get('border_orientation', 'horizontal')
#         border_position = float(request.POST.get('border_position', 50))
#         alert_sensitivity = float(request.POST.get('alert_sensitivity', 30))
#
#         # Validate orientation
#         if border_orientation not in ['horizontal', 'vertical']:
#             border_orientation = 'horizontal'
#
#         # Update predictor with enhanced border settings
#         predictor.update_border_settings(
#             enabled=border_enabled,
#             orientation=border_orientation,
#             position=border_position,
#             sensitivity=alert_sensitivity
#         )
#
#         # Reset statistics with enhanced border info
#         current_stats = {
#             'total_ships': 0,
#             'total_persons': 0,
#             'ship_types': {},
#             'current_ship_types': {},
#             'current_frame': 0,
#             'total_frames': 0,
#             'fps': 0,
#             'current_ships': 0,
#             'current_persons': 0,
#             'processing': True,
#             'progress_percentage': 0,
#             'video_name': video_file.name,
#             'avg_inference_time': 0,
#             'processed_frames': 0,
#             'skipped_frames': 0,
#             'border_violations': 0,
#             'border_alert': None,
#             'border_enabled': border_enabled,
#             'border_orientation': border_orientation
#         }
#
#         # Reset predictor statistics
#         predictor.reset_statistics()
#
#         # Save video to media/uploads
#         upload_dir = os.path.join(settings.MEDIA_ROOT, "uploads")
#         os.makedirs(upload_dir, exist_ok=True)
#
#         fs = FileSystemStorage(location=upload_dir)
#         filename = fs.save(video_file.name, video_file)
#         file_path = fs.path(filename)
#
#         # Validate video file
#         valid, msg = validate_video_file(file_path)
#         if not valid:
#             return JsonResponse({"success": False, "error": msg})
#
#         # Get video info
#         video_info = get_video_info(file_path)
#         if video_info:
#             current_stats['total_frames'] = video_info['total_frames']
#
#         # Store the current video path
#         current_video_path = file_path
#         processing_active = True
#
#         return JsonResponse({
#             "success": True,
#             "message": "Video uploaded successfully",
#             "border_enabled": border_enabled,
#             "border_orientation": border_orientation,
#             "border_position": border_position,
#             "alert_sensitivity": alert_sensitivity
#         })
#
#     return render(request, 'authority_ship_prediction.html')
#
# @csrf_exempt
# @login_required(login_url='login')
# def update_border_settings(request):
#     """
#     Enhanced API endpoint to update border settings with orientation support
#     """
#     global predictor, current_stats
#
#     if request.method == 'POST':
#         try:
#             data = json.loads(request.body)
#
#             border_enabled = data.get('border_enabled', False)
#             border_orientation = data.get('border_orientation', 'horizontal')
#             border_position = float(data.get('border_position', 50))
#             alert_sensitivity = float(data.get('alert_sensitivity', 30))
#
#             # Validate orientation
#             if border_orientation not in ['horizontal', 'vertical']:
#                 border_orientation = 'horizontal'
#
#             # Update predictor settings with orientation
#             predictor.update_border_settings(
#                 enabled=border_enabled,
#                 orientation=border_orientation,
#                 position=border_position,
#                 sensitivity=alert_sensitivity
#             )
#
#             # Update global stats
#             current_stats['border_enabled'] = border_enabled
#             current_stats['border_orientation'] = border_orientation
#
#             return JsonResponse({
#                 "success": True,
#                 "message": "Border settings updated",
#                 "settings": {
#                     "border_enabled": border_enabled,
#                     "border_orientation": border_orientation,
#                     "border_position": border_position,
#                     "alert_sensitivity": alert_sensitivity
#                 }
#             })
#
#         except Exception as e:
#             return JsonResponse({"success": False, "error": str(e)})
#
#     return JsonResponse({"success": False, "error": "Invalid request method"})
#
# @login_required(login_url='login')
# @never_cache
# def get_prediction_stream(request):
#     """
#     Enhanced video stream with horizontal and vertical border support
#     """
#     global current_video_path, processing_active
#
#     if current_video_path and os.path.exists(current_video_path) and processing_active:
#         return StreamingHttpResponse(
#             generate_predictions_with_enhanced_borders(current_video_path),
#             content_type="multipart/x-mixed-replace; boundary=frame"
#         )
#     else:
#         # Return a blank frame if no video is being processed
#         error_frame = create_blank_frame()
#         _, jpeg = cv2.imencode('.jpg', error_frame)
#         return StreamingHttpResponse(
#             iter([b'--frame\r\n'
#                   b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n']),
#             content_type="multipart/x-mixed-replace; boundary=frame"
#         )
#
# @login_required(login_url='login')
# @never_cache
# def get_prediction_stats(request):
#     """
#     Enhanced API endpoint with horizontal/vertical border statistics
#     """
#     global current_stats
#
#     # Convert any NumPy types to native Python types
#     cleaned_stats = convert_numpy_types(current_stats.copy())
#
#     return JsonResponse(cleaned_stats)
#
# @csrf_exempt
# @login_required(login_url='login')
# def stop_prediction(request):
#     """
#     API endpoint to stop current prediction
#     """
#     global processing_active, current_stats
#
#     if request.method == 'POST':
#         stop_processing()
#         return JsonResponse({"success": True, "message": "Prediction stopped"})
#
#     return JsonResponse({"success": False, "error": "Invalid request method"})
#
# def stop_processing():
#     """
#     Helper function to stop processing
#     """
#     global processing_active, current_stats, current_video_path
#
#     processing_active = False
#     current_stats['processing'] = False
#     current_video_path = None
#
#     # Clear frame buffer
#     while not frame_buffer.empty():
#         try:
#             frame_buffer.get_nowait()
#         except queue.Empty:
#             break
#
# def generate_predictions_with_enhanced_borders(file_path):
#     """
#     Enhanced frame processing with flexible horizontal/vertical border alert system
#     """
#     global current_stats, processing_active
#
#     cap = cv2.VideoCapture(file_path)
#
#     if not cap.isOpened():
#         error_frame = create_error_frame("Could not open video file")
#         _, jpeg = cv2.imencode('.jpg', error_frame)
#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
#         return
#
#     # Optimize video capture settings
#     cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
#
#     total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
#     original_fps = cap.get(cv2.CAP_PROP_FPS)
#     frame_count = 0
#     processed_count = 0
#
#     # Performance tracking
#     inference_times = []
#     fps_counter = 0
#     fps_start_time = time.time()
#
#     # Frame processing optimization
#     target_width = 800
#     jpeg_quality = 80
#
#     try:
#         while cap.isOpened() and processing_active:
#             ret, frame = cap.read()
#             if not ret:
#                 break
#
#             frame_count += 1
#             start_time = time.time()
#
#             try:
#                 # Use enhanced frame processing with flexible border checking
#                 ships, persons, violations = predictor.process_frame_optimized(frame)
#
#                 # Track if this frame was actually processed
#                 is_processed_frame = frame_count % predictor.frame_skip == 0
#                 if is_processed_frame:
#                     processed_count += 1
#                 else:
#                     current_stats['skipped_frames'] = int(current_stats.get('skipped_frames', 0) + 1)
#
#                 # Update statistics - CONVERT ALL VALUES TO NATIVE PYTHON TYPES
#                 current_stats['current_frame'] = int(frame_count)
#                 current_stats['total_frames'] = int(total_frames)
#                 current_stats['current_ships'] = int(len(ships))
#                 current_stats['current_persons'] = int(len(persons))
#                 current_stats['progress_percentage'] = float(round((frame_count / total_frames) * 100, 1)) if total_frames > 0 else 0.0
#                 current_stats['processed_frames'] = int(processed_count)
#                 current_stats['border_violations'] = int(predictor.border_violations)
#                 current_stats['border_orientation'] = str(predictor.border_orientation)
#
#                 # Enhanced border violation handling with orientation info
#                 if violations:
#                     # Set alert data for the most recent violation with enhanced details
#                     latest_violation = violations[-1]
#                     current_stats['border_alert'] = {
#                         'ship_type': str(latest_violation['ship_type']),
#                         'violation_type': str(latest_violation['violation_type']),
#                         'orientation': str(latest_violation.get('orientation', predictor.border_orientation)),
#                         'distance': float(latest_violation['distance']),
#                         'confidence': float(latest_violation['confidence']),
#                         'border_position': float(latest_violation.get('border_position', predictor.border_position))
#                     }
#                 else:
#                     current_stats['border_alert'] = None
#
#                 # Count ship types in current frame
#                 current_frame_ship_types = {}
#                 for ship in ships:
#                     ship_type = str(ship.get('ship_type', 'Unknown'))
#                     current_frame_ship_types[ship_type] = int(current_frame_ship_types.get(ship_type, 0) + 1)
#
#                 # Update current frame ship types
#                 current_stats['current_ship_types'] = current_frame_ship_types.copy()
#
#                 # Update cumulative ship types (only for processed frames)
#                 if is_processed_frame:
#                     for ship_type, count in current_frame_ship_types.items():
#                         if ship_type not in current_stats['ship_types']:
#                             current_stats['ship_types'][ship_type] = 0
#                         current_stats['ship_types'][ship_type] = int(current_stats['ship_types'][ship_type] + count)
#
#                     # Update cumulative totals
#                     current_stats['total_ships'] = int(current_stats.get('total_ships', 0) + len(ships))
#                     current_stats['total_persons'] = int(current_stats.get('total_persons', 0) + len(persons))
#
#                 # Draw detections with enhanced visualization for both orientations
#                 frame = predictor.draw_detections_enhanced(frame, ships, persons, violations)
#
#                 # Add comprehensive stats overlay with orientation info
#                 inference_time = time.time() - start_time
#                 inference_times.append(inference_time)
#
#                 # Keep only last 30 inference times for average
#                 if len(inference_times) > 30:
#                     inference_times.pop(0)
#
#                 current_stats['avg_inference_time'] = float(round(sum(inference_times) / len(inference_times) * 1000, 1))
#
#                 frame = predictor.add_statistics_overlay(frame, ships, persons, violations,
#                                                        inference_time, frame_count, total_frames)
#
#             except Exception as e:
#                 # Draw error on frame but continue processing
#                 cv2.putText(frame, f"Detection Error: {str(e)[:50]}", (10, 30),
#                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
#
#             # Calculate and update FPS
#             fps_counter += 1
#             if fps_counter % 30 == 0:  # Update FPS every 30 frames
#                 fps_end_time = time.time()
#                 current_stats['fps'] = float(round(30 / (fps_end_time - fps_start_time), 1))
#                 fps_start_time = fps_end_time
#
#             # Optimize frame for streaming
#             frame = optimize_frame_for_streaming(frame, target_width)
#
#             # Encode with optimized settings
#             encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
#             success, jpeg = cv2.imencode('.jpg', frame, encode_param)
#
#             if success:
#                 yield (b'--frame\r\n'
#                        b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
#
#             # Dynamic sleep based on original video FPS
#             if original_fps > 0:
#                 sleep_time = max(0.01, 1.0 / original_fps - inference_time)
#                 time.sleep(sleep_time)
#
#     except Exception as e:
#         error_frame = create_error_frame(f"Streaming error: {str(e)}")
#         _, jpeg = cv2.imencode('.jpg', error_frame)
#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n\r\n')
#
#     finally:
#         cap.release()
#         current_stats['processing'] = False
#         processing_active = False
#
# def optimize_frame_for_streaming(frame, target_width=800):
#     """
#     Optimize frame size for better streaming performance
#     """
#     try:
#         height, width = frame.shape[:2]
#
#         # Resize if frame is too large
#         if width > target_width:
#             scale = target_width / width
#             new_width = target_width
#             new_height = int(height * scale)
#             frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
#
#         return frame
#     except Exception as e:
#         return frame
#
# def create_error_frame(message):
#     """Create an error frame with message"""
#     frame = np.zeros((480, 640, 3), dtype=np.uint8)
#     cv2.putText(frame, "ERROR", (280, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 3)
#
#     # Split long messages into multiple lines
#     words = message.split()
#     lines = []
#     current_line = ""
#
#     for word in words:
#         if len(current_line + " " + word) < 60:
#             current_line += " " + word if current_line else word
#         else:
#             lines.append(current_line)
#             current_line = word
#
#     if current_line:
#         lines.append(current_line)
#
#     y_start = 280
#     for i, line in enumerate(lines[:3]):  # Max 3 lines
#         cv2.putText(frame, line, (20, y_start + i * 30),
#                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#
#     return frame
#
# def create_blank_frame():
#     """Create a blank frame with enhanced message"""
#     frame = np.zeros((480, 640, 3), dtype=np.uint8)
#     cv2.putText(frame, "No Video Processing", (160, 200),
#                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
#     cv2.putText(frame, "Upload a video to start detection", (120, 240),
#                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
#
#     # Add enhanced border instructions
#     cv2.putText(frame, "Configure horizontal or vertical border above", (90, 280),
#                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)
#     cv2.putText(frame, "Alt+H: Horizontal | Alt+V: Vertical", (130, 300),
#                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)
#
#     return frame
#
# ###################################################################################################################


