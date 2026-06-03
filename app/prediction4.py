import cv2
import torch
from ultralytics import YOLO
import numpy as np
import os
from pathlib import Path
import time
from collections import deque
import logging
import math

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedShipPersonPredictor:
    def __init__(self, ship_model_path=None, confidence_threshold=0.6, 
                 inference_size=640, use_half_precision=True, custom_ship_names=None):
        """
        Enhanced predictor with improved accuracy, speed optimizations, and flexible border alert system
        """
        self.confidence_threshold = confidence_threshold
        self.inference_size = inference_size
        self.use_half_precision = use_half_precision and torch.cuda.is_available()
        self.ship_model = None
        self.person_model = None
        self.custom_ship_names = custom_ship_names
        
        # Performance tracking
        self.fps_queue = deque(maxlen=30)
        self.frame_times = deque(maxlen=30)
        
        # Frame skipping for performance
        self.frame_skip = 2  # Process every 2nd frame
        self.frame_counter = 0
        self.last_detections = {'ships': [], 'persons': []}
        
        # Model warming
        self.model_warmed = False
        
        # Will be populated after loading the model
        self.ship_classes = []
        self.actual_model_classes = {}
        
        # Ship type colors for visualization (BGR format for OpenCV)
        self.ship_type_colors = {}
        self.default_colors = [
            (0, 0, 255),      # Red
            (0, 165, 255),    # Orange
            (0, 255, 255),    # Yellow
            (0, 255, 0),      # Green
            (255, 0, 255),    # Magenta
            (128, 0, 128),    # Purple
            (255, 255, 0),    # Cyan
            (203, 192, 255),  # Pink
            (64, 64, 64),     # Dark Gray
            (19, 69, 139),    # Brown
            (255, 20, 147),   # Deep Pink
            (0, 191, 255),    # Deep Sky Blue
        ]
        
        # Default colors
        self.colors = {
            'ship': (0, 255, 0),     # Green
            'person': (0, 0, 255),   # Red (BGR format)
            'border_line': (0, 255, 255),  # Yellow for border line
            'alert_zone': (0, 0, 255),     # Red for alert zone
        }
        
        # Statistics tracking
        self.ship_type_counts = {}
        self.person_count = 0
        
        # Enhanced border line and alert system with orientation support
        self.border_enabled = False
        self.border_orientation = 'horizontal'  # 'horizontal' or 'vertical'
        self.border_position = 50  # percentage from top/left
        self.alert_sensitivity = 30  # pixels
        self.border_violations = 0
        self.last_violations = []  # Track recent violations to avoid spam
        
        # Initialize models
        self.load_models(ship_model_path)
        self.setup_ship_classes()
        self.optimize_models()
    
    def load_models(self, ship_model_path=None):
        """Load and initialize YOLO models with optimizations"""
        logger.info("Loading and optimizing models...")
        
        try:
            # Load ship detection model
            if ship_model_path and os.path.exists(ship_model_path):
                logger.info(f"Loading custom ship model: {ship_model_path}")
                self.ship_model = YOLO(ship_model_path)
                self.is_custom_ship_model = True
            else:
                logger.info("Loading pretrained YOLOv8n for ship detection...")
                self.ship_model = YOLO('yolov8n.pt')
                self.is_custom_ship_model = False
            
            # Use same model for person detection to reduce memory usage
            logger.info("Using same model for person detection...")
            self.person_model = self.ship_model if not self.is_custom_ship_model else YOLO('yolov8n.pt')
            
            logger.info("Models loaded successfully!")
            
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            raise
    
    def setup_ship_classes(self):
        """Setup ship classes based on the actual model"""
        try:
            if self.is_custom_ship_model and hasattr(self.ship_model, 'names'):
                # Get actual class names from the model
                self.actual_model_classes = self.ship_model.names
                self.ship_classes = list(self.actual_model_classes.values())
                
                logger.info(f"Custom model detected with classes: {self.ship_classes}")
                
                # Setup colors for each ship type
                for i, ship_type in enumerate(self.ship_classes):
                    if ship_type not in self.ship_type_colors:
                        color_idx = i % len(self.default_colors)
                        self.ship_type_colors[ship_type] = self.default_colors[color_idx]
                
                # Initialize counters
                self.ship_type_counts = {ship_type: 0 for ship_type in self.ship_classes}
                
            else:
                # Using pretrained model
                self.ship_classes = ['Ship']  # Generic ship class
                self.ship_type_colors['Ship'] = (0, 255, 0)
                self.ship_type_counts = {'Ship': 0}
                
                logger.info("Using pretrained model - will detect generic ships")
            
        except Exception as e:
            logger.error(f"Error setting up ship classes: {e}")
            # Fallback
            self.ship_classes = ['Ship']
            self.ship_type_colors['Ship'] = (0, 255, 0)
            self.ship_type_counts = {'Ship': 0}
    
    def optimize_models(self):
        """Apply advanced optimization techniques to models"""
        try:
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
            logger.info(f"Using device: {device}")
            
            # Configure model settings for better performance
            if hasattr(self.ship_model, 'model'):
                # Set model to evaluation mode
                self.ship_model.model.eval()
                # Disable gradient computation
                for param in self.ship_model.model.parameters():
                    param.requires_grad = False
            
            if hasattr(self.person_model, 'model') and self.person_model != self.ship_model:
                self.person_model.model.eval()
                for param in self.person_model.model.parameters():
                    param.requires_grad = False
            
            # Enable half precision if supported
            if self.use_half_precision and torch.cuda.is_available():
                try:
                    if hasattr(self.ship_model.model, 'half'):
                        self.ship_model.model.half()
                    if hasattr(self.person_model.model, 'half') and self.person_model != self.ship_model:
                        self.person_model.model.half()
                    logger.info("Half precision enabled for faster inference")
                except Exception as e:
                    logger.warning(f"Half precision not available: {e}")
                    self.use_half_precision = False
            
            logger.info("Models optimized successfully!")
            
        except Exception as e:
            logger.error(f"Error optimizing models: {e}")
    
    def warm_up_models(self, frame_shape):
        """Warm up models with actual frame dimensions"""
        if not self.model_warmed:
            try:
                logger.info("Warming up models with actual frame dimensions...")
                h, w = frame_shape[:2]
                dummy_frame = np.random.randint(0, 255, (h, w, 3), dtype=np.uint8)
                
                # Warm up with multiple sizes
                for size in [self.inference_size, min(640, max(h, w))]:
                    for _ in range(2):
                        _ = self.ship_model(dummy_frame, imgsz=size, verbose=False, 
                                          conf=0.1, iou=0.5, half=self.use_half_precision)
                        if self.person_model != self.ship_model:
                            _ = self.person_model(dummy_frame, imgsz=size, verbose=False, 
                                                conf=0.1, iou=0.5, half=self.use_half_precision)
                
                self.model_warmed = True
                logger.info("Models warmed up successfully!")
                
            except Exception as e:
                logger.warning(f"Model warm-up failed: {e}")
    
    def update_border_settings(self, enabled=None, orientation=None, position=None, sensitivity=None):
        """Update border line settings with orientation support"""
        if enabled is not None:
            self.border_enabled = enabled
            logger.info(f"Border line {'enabled' if enabled else 'disabled'}")
        
        if orientation is not None:
            if orientation in ['horizontal', 'vertical']:
                self.border_orientation = orientation
                logger.info(f"Border orientation set to {orientation}")
            else:
                logger.warning(f"Invalid orientation: {orientation}. Using 'horizontal'")
                self.border_orientation = 'horizontal'
        
        if position is not None:
            self.border_position = max(10, min(90, position))  # Clamp between 10-90%
            logger.info(f"Border position set to {self.border_position}%")
        
        if sensitivity is not None:
            self.alert_sensitivity = max(5, min(100, sensitivity))  # Clamp between 5-100px
            logger.info(f"Alert sensitivity set to {self.alert_sensitivity}px")
    
    def get_ship_type_from_class_id(self, class_id):
        """Get accurate ship type from class ID"""
        try:
            if self.is_custom_ship_model:
                # Use actual model class names
                if class_id in self.actual_model_classes:
                    return self.actual_model_classes[class_id]
                elif hasattr(self.ship_model, 'names') and class_id < len(self.ship_model.names):
                    return self.ship_model.names[class_id]
                else:
                    return f"Unknown Ship Type {class_id}"
            else:
                # For pretrained model, return generic type
                return "Ship"
                
        except Exception as e:
            logger.error(f"Error getting ship type for class {class_id}: {e}")
            return f"Ship Type {class_id}"
    
    def detect_ships_with_type(self, frame):
        """Enhanced ship detection with improved accuracy and speed"""
        detections = []
        
        try:
            # Dynamic inference size based on frame size
            h, w = frame.shape[:2]
            dynamic_size = min(self.inference_size, max(h, w, 416))
            
            # Run inference with optimized settings for accuracy
            results = self.ship_model(
                frame,
                imgsz=dynamic_size,
                conf=self.confidence_threshold,
                iou=0.4,
                verbose=False,
                half=self.use_half_precision,
                augment=False,
                agnostic_nms=False,
                max_det=50,
            )
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    xyxy = boxes.xyxy.cpu().numpy()
                    conf = boxes.conf.cpu().numpy()
                    cls = boxes.cls.cpu().numpy().astype(int)
                    
                    # Apply additional confidence filtering
                    valid_indices = conf > self.confidence_threshold
                    
                    for i, is_valid in enumerate(valid_indices):
                        if not is_valid:
                            continue
                        
                        # Convert to native Python types immediately
                        x1, y1, x2, y2 = [int(coord) for coord in xyxy[i]]
                        confidence = float(conf[i])
                        class_id = int(cls[i])
                        
                        # Calculate box dimensions for validation
                        box_width = x2 - x1
                        box_height = y2 - y1
                        box_area = box_width * box_height
                        frame_area = h * w
                        
                        # Filter out boxes that are too large (likely false positives)
                        if box_area > (frame_area * 0.8):
                            continue
                        
                        # Filter out boxes that are too small or have unusual aspect ratios
                        if box_width < 20 or box_height < 20:
                            continue
                        
                        aspect_ratio = box_width / box_height if box_height > 0 else 0
                        if aspect_ratio > 10 or aspect_ratio < 0.1:
                            continue
                        
                        # Calculate center point
                        center_x = int((x1 + x2) // 2)
                        center_y = int((y1 + y2) // 2)
                        
                        if self.is_custom_ship_model:
                            # Get accurate ship type from model
                            ship_type = self.get_ship_type_from_class_id(class_id)
                            
                            # Ensure we have a color for this ship type
                            if ship_type not in self.ship_type_colors:
                                color_idx = len(self.ship_type_colors) % len(self.default_colors)
                                self.ship_type_colors[ship_type] = self.default_colors[color_idx]
                            
                            detections.append({
                                'bbox': [x1, y1, x2, y2],
                                'confidence': confidence,
                                'ship_type': ship_type,
                                'class_id': class_id,
                                'detection_type': 'ship',
                                'center': [center_x, center_y]
                            })
                            
                            # Update statistics
                            if ship_type in self.ship_type_counts:
                                self.ship_type_counts[ship_type] += 1
                            else:
                                self.ship_type_counts[ship_type] = 1
                        else:
                            # Using pretrained model - filter for boat-like objects
                            class_name = result.names[class_id] if hasattr(result, 'names') else 'unknown'
                            
                            # More specific filtering for boat-related classes
                            boat_classes = ['boat', 'ship', 'sailboat', 'yacht']
                            if any(boat_class in class_name.lower() for boat_class in boat_classes):
                                detections.append({
                                    'bbox': [x1, y1, x2, y2],
                                    'confidence': confidence,
                                    'ship_type': 'Ship',
                                    'class_id': class_id,
                                    'detection_type': 'ship',
                                    'center': [center_x, center_y]
                                })
                                
                                self.ship_type_counts['Ship'] += 1
        
        except Exception as e:
            logger.error(f"Error in ship detection: {e}")
        
        return detections

    def detect_persons_optimized(self, frame):
        """Improved person detection with better filtering"""
        detections = []
        
        try:
            # Use lower confidence threshold for person detection
            person_confidence = max(0.4, self.confidence_threshold * 0.7)
            
            # Dynamic inference size
            h, w = frame.shape[:2]
            dynamic_size = min(640, max(h, w, 416))
            
            results = self.person_model(
                frame,
                imgsz=dynamic_size,
                conf=person_confidence,
                classes=[0],  # Only detect persons (class 0 in COCO)
                verbose=False,
                half=self.use_half_precision,
                augment=False,
                agnostic_nms=False,
                iou=0.5,
                max_det=30
            )
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    xyxy = boxes.xyxy.cpu().numpy()
                    conf = boxes.conf.cpu().numpy()
                    
                    # Apply confidence filtering
                    valid_indices = conf > person_confidence
                    
                    for i, is_valid in enumerate(valid_indices):
                        if not is_valid:
                            continue
                        
                        # Convert to native Python types immediately
                        x1, y1, x2, y2 = [int(coord) for coord in xyxy[i]]
                        confidence = float(conf[i])
                        
                        # Additional filtering for person detections
                        width = x2 - x1
                        height = y2 - y1
                        aspect_ratio = height / width if width > 0 else 0
                        
                        # Person validation: reasonable size and aspect ratio
                        if (width > 15 and height > 20 and 
                            aspect_ratio > 1.2 and aspect_ratio < 4.0 and
                            width < w * 0.5 and height < h * 0.8):
                            
                            # Calculate center point
                            center_x = int((x1 + x2) // 2)
                            center_y = int((y1 + y2) // 2)
                            
                            detections.append({
                                'bbox': [x1, y1, x2, y2],
                                'confidence': confidence,
                                'class_id': 0,
                                'detection_type': 'person',
                                'center': [center_x, center_y]
                            })
                            
                            self.person_count += 1
        
        except Exception as e:
            logger.error(f"Error in person detection: {e}")
        
        return detections

    def check_border_violations(self, ship_detections, frame_shape):
        """Enhanced border violation detection with horizontal and vertical support"""
        violations = []
        
        if not self.border_enabled or not ship_detections:
            return violations
        
        h, w = frame_shape[:2]
        
        # Calculate border line position based on orientation
        if self.border_orientation == 'horizontal':
            border_line = int(h * (self.border_position / 100.0))
        else:  # vertical
            border_line = int(w * (self.border_position / 100.0))
        
        for ship in ship_detections:
            try:
                # Safely extract center coordinates
                center = ship.get('center', [0, 0])
                if not isinstance(center, (list, tuple)) or len(center) < 2:
                    continue
                
                center_x, center_y = int(center[0]), int(center[1])
                bbox = ship.get('bbox', [0, 0, 0, 0])
                
                if not isinstance(bbox, (list, tuple)) or len(bbox) < 4:
                    continue
                
                x1, y1, x2, y2 = [int(coord) for coord in bbox[:4]]
                
                # Calculate distance and check violations based on orientation
                violation_detected = False
                violation_type = ""
                distance_to_border = 0
                
                if self.border_orientation == 'horizontal':
                    # Horizontal border line logic
                    distance_to_border = abs(center_y - border_line)
                    ship_top = y1
                    ship_bottom = y2
                    
                    # Check for violation based on sensitivity
                    if distance_to_border <= self.alert_sensitivity:
                        if center_y > border_line:
                            violation_type = "APPROACHING_FROM_BELOW"
                        else:
                            violation_type = "APPROACHING_FROM_ABOVE"
                        violation_detected = True
                    
                    # More strict check for actual crossing
                    if (ship_top <= border_line <= ship_bottom) or (ship_bottom <= border_line <= ship_top):
                        violation_type = "CROSSING_HORIZONTAL_BORDER"
                        violation_detected = True
                
                else:  # vertical border line
                    # Vertical border line logic
                    distance_to_border = abs(center_x - border_line)
                    ship_left = x1
                    ship_right = x2
                    
                    # Check for violation based on sensitivity
                    if distance_to_border <= self.alert_sensitivity:
                        if center_x > border_line:
                            violation_type = "APPROACHING_FROM_RIGHT"
                        else:
                            violation_type = "APPROACHING_FROM_LEFT"
                        violation_detected = True
                    
                    # More strict check for actual crossing
                    if (ship_left <= border_line <= ship_right) or (ship_right <= border_line <= ship_left):
                        violation_type = "CROSSING_VERTICAL_BORDER"
                        violation_detected = True
                
                if violation_detected:
                    # Check if this is a new violation (avoid spam)
                    ship_type = str(ship.get('ship_type', 'Unknown'))
                    violation_key = f"{ship_type}_{center_x}_{center_y}_{self.border_orientation}"
                    current_time = time.time()
                    
                    # Clean old violations (older than 5 seconds)
                    self.last_violations = [(k, t) for k, t in self.last_violations if current_time - t < 5.0]
                    
                    # Check if this is a duplicate recent violation
                    is_duplicate = any(k == violation_key for k, t in self.last_violations if current_time - t < 2.0)
                    
                    if not is_duplicate:
                        violation_info = {
                            'ship_type': ship_type,
                            'confidence': float(ship.get('confidence', 0.0)),
                            'center': [center_x, center_y],
                            'distance': float(distance_to_border),
                            'violation_type': violation_type,
                            'orientation': self.border_orientation,
                            'border_position': self.border_position,
                            'timestamp': current_time
                        }
                        
                        violations.append(violation_info)
                        self.last_violations.append((violation_key, current_time))
                        self.border_violations += 1
                        
            except Exception as e:
                logger.error(f"Error checking border violation: {e}")
                continue
        
        return violations
    
    def process_frame_optimized(self, frame):
        """Optimized frame processing with frame skipping and enhanced border checking"""
        self.frame_counter += 1
        
        # Warm up models if not done
        if not self.model_warmed:
            self.warm_up_models(frame.shape)
        
        # Frame skipping for performance
        if self.frame_counter % self.frame_skip != 0:
            # Return last detections for skipped frames
            return self.last_detections['ships'], self.last_detections['persons'], []
        
        # Process current frame
        ships = self.detect_ships_with_type(frame)
        persons = self.detect_persons_optimized(frame)
        
        # Check border violations with enhanced logic
        violations = self.check_border_violations(ships, frame.shape)
        
        # Store detections for frame skipping
        self.last_detections = {'ships': ships, 'persons': persons}
        
        return ships, persons, violations
    
    def draw_border_line(self, frame):
        """Enhanced border line drawing with horizontal and vertical support"""
        if not self.border_enabled:
            return frame

        h, w = frame.shape[:2]
        
        if self.border_orientation == 'horizontal':
            # Horizontal border line
            border_line = int(h * (self.border_position / 100.0))
            
            # Draw main border line
            cv2.line(frame, (0, border_line), (w, border_line), self.colors['border_line'], 3)
            
            # Draw alert zones (sensitivity areas)
            alert_zone_top = max(0, border_line - self.alert_sensitivity)
            alert_zone_bottom = min(h, border_line + self.alert_sensitivity)
            
            # Draw semi-transparent alert zones
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, int(alert_zone_top)), (w, int(alert_zone_bottom)), 
                        self.colors['alert_zone'], -1)
            cv2.addWeighted(overlay, 0.1, frame, 0.9, 0, frame)
            
            # Draw sensitivity zone boundaries
            cv2.line(frame, (0, int(alert_zone_top)), (w, int(alert_zone_top)), (0, 100, 255), 1)
            cv2.line(frame, (0, int(alert_zone_bottom)), (w, int(alert_zone_bottom)), (0, 100, 255), 1)
            
            # Add border line labels
            cv2.putText(frame, f"HORIZONTAL BORDER ({self.border_position}%)", 
                    (10, border_line - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 
                    self.colors['border_line'], 2)
            
            cv2.putText(frame, f"ALERT ZONE ±{self.alert_sensitivity}px", 
                    (10, border_line + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 
                    (0, 100, 255), 1)
            
        else:  # vertical border line
            # Vertical border line
            border_line = int(w * (self.border_position / 100.0))
            
            # Draw main border line
            cv2.line(frame, (border_line, 0), (border_line, h), self.colors['border_line'], 3)
            
            # Draw alert zones (sensitivity areas)
            alert_zone_left = max(0, border_line - self.alert_sensitivity)
            alert_zone_right = min(w, border_line + self.alert_sensitivity)
            
            # Draw semi-transparent alert zones
            overlay = frame.copy()
            cv2.rectangle(overlay, (int(alert_zone_left), 0), (int(alert_zone_right), h), 
                        self.colors['alert_zone'], -1)
            cv2.addWeighted(overlay, 0.1, frame, 0.9, 0, frame)
            
            # Draw sensitivity zone boundaries
            cv2.line(frame, (int(alert_zone_left), 0), (int(alert_zone_left), h), (0, 100, 255), 1)
            cv2.line(frame, (int(alert_zone_right), 0), (int(alert_zone_right), h), (0, 100, 255), 1)
            
            # Add border line labels (rotated text for vertical)
            cv2.putText(frame, f"VERTICAL BORDER ({self.border_position}%)", 
                    (border_line + 10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 
                    self.colors['border_line'], 2)
            
            cv2.putText(frame, f"ALERT ±{self.alert_sensitivity}px", 
                    (border_line + 10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, 
                    (0, 100, 255), 1)
        
        return frame
    
    def draw_detections_enhanced(self, frame, ship_detections, person_detections, violations=None):
        """Enhanced drawing with better bounding box sizing and violation highlights for both orientations"""
        import numpy as np
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 2
        
        def safe_int(value, default=0):
            """Safely convert any value to integer"""
            try:
                if hasattr(value, 'item'):  # numpy types
                    return int(value.item())
                elif hasattr(value, '__int__'):
                    return int(value)
                elif isinstance(value, (int, float, str)):
                    return int(float(value))
                else:
                    return default
            except (ValueError, TypeError):
                return default
        
        def safe_convert_coords(bbox):
            """Safely convert bbox coordinates to valid integers"""
            if not isinstance(bbox, (list, tuple, np.ndarray)) or len(bbox) < 4:
                return None
            
            try:
                return [
                    safe_int(bbox[0], 0),
                    safe_int(bbox[1], 0),
                    safe_int(bbox[2], 0),
                    safe_int(bbox[3], 0)
                ]
            except (ValueError, TypeError, IndexError):
                return None
        
        def safe_convert_color(color):
            """Safely convert color to valid BGR tuple"""
            if not isinstance(color, (tuple, list)) or len(color) != 3:
                return (0, 255, 0)
            
            try:
                return tuple(max(0, min(255, safe_int(c, 0))) for c in color)
            except (ValueError, TypeError):
                return (0, 255, 0)
        
        try:
            # Draw border line first (supports both orientations)
            frame = self.draw_border_line(frame)
            
            # Create set of violating ships for highlighting
            violating_ships = set()
            if violations:
                for violation in violations:
                    center = violation.get('center', [0, 0])
                    if isinstance(center, (list, tuple)) and len(center) >= 2:
                        try:
                            center_x = safe_int(center[0], 0)
                            center_y = safe_int(center[1], 0)
                            violating_ships.add((center_x, center_y))
                        except (ValueError, TypeError):
                            continue
            
            # Get frame dimensions for bounds checking
            frame_h, frame_w = frame.shape[:2]
            
            # Draw ship detections with type-specific colors and enhanced violation highlights
            for ship in ship_detections:
                try:
                    # Safely extract and convert bbox coordinates
                    bbox = ship.get('bbox', [0, 0, 0, 0])
                    coords = safe_convert_coords(bbox)
                    if coords is None:
                        continue
                    
                    x1, y1, x2, y2 = coords
                    
                    # Validate coordinates and bounds
                    if (x1 >= x2 or y1 >= y2 or 
                        x1 >= frame_w or y1 >= frame_h or 
                        x2 <= 0 or y2 <= 0):
                        continue
                    
                    # Clamp coordinates to frame bounds
                    x1 = max(0, min(x1, frame_w - 1))
                    y1 = max(0, min(y1, frame_h - 1))
                    x2 = max(x1 + 1, min(x2, frame_w))
                    y2 = max(y1 + 1, min(y2, frame_h))
                    
                    confidence = float(ship.get('confidence', 0.0))
                    ship_type = str(ship.get('ship_type', 'Unknown'))
                    
                    # Safely extract center coordinates
                    center_raw = ship.get('center', [(x1 + x2) // 2, (y1 + y2) // 2])
                    center_x, center_y = (x1 + x2) // 2, (y1 + y2) // 2  # Default
                    
                    if isinstance(center_raw, (list, tuple)) and len(center_raw) >= 2:
                        center_x = safe_int(center_raw[0], (x1 + x2) // 2)
                        center_y = safe_int(center_raw[1], (y1 + y2) // 2)
                    
                    center = (center_x, center_y)
                    
                    # Get color for this ship type
                    color = self.ship_type_colors.get(ship_type, self.colors['ship'])
                    color = safe_convert_color(color)
                    
                    # Draw normal bounding box with safe coordinates
                    if x2 > x1 and y2 > y1:
                        try:
                            # Convert to tuple of integers
                            pt1 = (int(x1), int(y1))
                            pt2 = (int(x2), int(y2))
                            cv2.rectangle(frame, pt1, pt2, color, thickness)
                        except Exception as e:
                            logger.error(f"Error drawing ship rectangle: {e}")
                            continue
                    
                    # Enhanced highlighting for violating ships
                    if center in violating_ships:
                        try:
                            # Draw thick red border for violations
                            highlight_x1 = max(0, x1 - 3)
                            highlight_y1 = max(0, y1 - 3)
                            highlight_x2 = min(frame_w, x2 + 3)
                            highlight_y2 = min(frame_h, y2 + 3)
                            
                            if highlight_x2 > highlight_x1 and highlight_y2 > highlight_y1:
                                pt1 = (int(highlight_x1), int(highlight_y1))
                                pt2 = (int(highlight_x2), int(highlight_y2))
                                cv2.rectangle(frame, pt1, pt2, (0, 0, 255), thickness + 3)
                            
                            # Add pulsing effect with orientation-specific indicator
                            pulse_intensity = int(127 + 127 * abs(math.sin(time.time() * 4)))
                            pulse_intensity = max(0, min(255, pulse_intensity))
                            pulse_color = (0, 0, pulse_intensity)
                            
                            # Draw orientation indicator
                            if self.border_orientation == 'horizontal':
                                # Horizontal arrows for horizontal border
                                cv2.arrowedLine(frame, (center_x - 20, center_y), (center_x + 20, center_y), 
                                              pulse_color, 3, tipLength=0.3)
                            else:
                                # Vertical arrows for vertical border
                                cv2.arrowedLine(frame, (center_x, center_y - 20), (center_x, center_y + 20), 
                                              pulse_color, 3, tipLength=0.3)
                            
                            # Outer pulse rectangle
                            pulse_x1 = max(0, x1 - 2)
                            pulse_y1 = max(0, y1 - 2)
                            pulse_x2 = min(frame_w, x2 + 2)
                            pulse_y2 = min(frame_h, y2 + 2)
                            
                            if pulse_x2 > pulse_x1 and pulse_y2 > pulse_y1:
                                pt1 = (int(pulse_x1), int(pulse_y1))
                                pt2 = (int(pulse_x2), int(pulse_y2))
                                cv2.rectangle(frame, pt1, pt2, pulse_color, 2)
                                            
                        except Exception as e:
                            logger.error(f"Error drawing violation highlight: {e}")
                    
                    # Enhanced label with ship type and violation status
                    try:
                        violation_prefix = "⚠️ VIOLATION - " if center in violating_ships else ""
                        label = f"{violation_prefix}{ship_type} {confidence:.2f}"
                        
                        (text_width, text_height), baseline = cv2.getTextSize(label, font, font_scale, 1)
                        
                        # Ensure label fits within frame bounds
                        label_y = max(text_height + baseline + 5, min(y1 - 5, frame_h - 10))
                        label_x = max(5, min(x1, frame_w - text_width - 10))
                        
                        # Use red background for violating ships
                        bg_color = (0, 0, 255) if center in violating_ships else color
                        
                        # Draw label background with bounds checking
                        bg_x1 = max(0, label_x - 2)
                        bg_y1 = max(0, label_y - text_height - baseline - 2)
                        bg_x2 = min(frame_w, label_x + text_width + 4)
                        bg_y2 = min(frame_h, label_y + baseline + 2)
                        
                        if bg_x2 > bg_x1 and bg_y2 > bg_y1:
                            pt1 = (int(bg_x1), int(bg_y1))
                            pt2 = (int(bg_x2), int(bg_y2))
                            cv2.rectangle(frame, pt1, pt2, bg_color, -1)
                            cv2.putText(frame, label, (int(label_x), int(label_y - baseline)), 
                                    font, font_scale, (255, 255, 255), 1)
                    
                    except Exception as e:
                        logger.error(f"Error drawing ship label: {e}")
                    
                    # Draw center point with bounds checking
                    try:
                        if 0 <= center_x < frame_w and 0 <= center_y < frame_h:
                            cv2.circle(frame, (int(center_x), int(center_y)), 3, color, -1)
                    except Exception as e:
                        logger.error(f"Error drawing center point: {e}")
                            
                except Exception as e:
                    logger.error(f"Error drawing ship detection: {e}")
                    continue
            
            # Draw person detections
            for person in person_detections:
                try:
                    # Safely extract and convert bbox coordinates
                    bbox = person.get('bbox', [0, 0, 0, 0])
                    coords = safe_convert_coords(bbox)
                    if coords is None:
                        continue
                    
                    x1, y1, x2, y2 = coords
                    
                    # Validate coordinates and bounds
                    if (x1 >= x2 or y1 >= y2 or 
                        x1 >= frame_w or y1 >= frame_h or 
                        x2 <= 0 or y2 <= 0):
                        continue
                    
                    # Clamp coordinates to frame bounds
                    x1 = max(0, min(x1, frame_w - 1))
                    y1 = max(0, min(y1, frame_h - 1))
                    x2 = max(x1 + 1, min(x2, frame_w))
                    y2 = max(y1 + 1, min(y2, frame_h))
                    
                    confidence = float(person.get('confidence', 0.0))
                    
                    # Ensure person color is valid
                    person_color = safe_convert_color(self.colors.get('person', (0, 0, 255)))
                    
                    # Draw bounding box
                    if x2 > x1 and y2 > y1:
                        try:
                            pt1 = (int(x1), int(y1))
                            pt2 = (int(x2), int(y2))
                            cv2.rectangle(frame, pt1, pt2, person_color, thickness)
                        except Exception as e:
                            logger.error(f"Error drawing person rectangle: {e}")
                            continue
                    
                    # Draw label
                    try:
                        label = f"Person {confidence:.2f}"
                        (text_width, text_height), baseline = cv2.getTextSize(label, font, font_scale, 1)
                        
                        # Ensure label fits within frame bounds
                        label_y = max(text_height + baseline + 5, min(y1 - 5, frame_h - 10))
                        label_x = max(5, min(x1, frame_w - text_width - 10))
                        
                        # Draw label background with bounds checking
                        bg_x1 = max(0, label_x - 2)
                        bg_y1 = max(0, label_y - text_height - baseline - 2)
                        bg_x2 = min(frame_w, label_x + text_width + 4)
                        bg_y2 = min(frame_h, label_y + baseline + 2)
                        
                        if bg_x2 > bg_x1 and bg_y2 > bg_y1:
                            pt1 = (int(bg_x1), int(bg_y1))
                            pt2 = (int(bg_x2), int(bg_y2))
                            cv2.rectangle(frame, pt1, pt2, person_color, -1)
                            cv2.putText(frame, label, (int(label_x), int(label_y - baseline)), 
                                    font, font_scale, (255, 255, 255), 1)
                    
                    except Exception as e:
                        logger.error(f"Error drawing person label: {e}")
                            
                except Exception as e:
                    logger.error(f"Error drawing person detection: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error drawing detections: {e}")
        
        return frame
    
    def add_statistics_overlay(self, frame, ship_detections, person_detections, violations=None,
                             inference_time=None, frame_count=None, total_frames=None):
        """Add compact statistics overlay with enhanced border violation info"""
        
        try:
            # Count ship types in current frame
            current_ship_types = {}
            for ship in ship_detections:
                ship_type = ship['ship_type']
                current_ship_types[ship_type] = current_ship_types.get(ship_type, 0) + 1
            
            # Prepare compact info
            info_lines = []
            
            # Frame and detection info
            if frame_count is not None and total_frames is not None:
                progress = (frame_count / total_frames) * 100
                info_lines.append(f"Frame: {frame_count}/{total_frames} ({progress:.1f}%) | Ships: {len(ship_detections)} | Persons: {len(person_detections)}")
            else:
                info_lines.append(f"Ships: {len(ship_detections)} | Persons: {len(person_detections)}")
            
            # Performance info
            if inference_time is not None:
                fps = 1.0 / inference_time if inference_time > 0 else 0
                info_lines.append(f"FPS: {fps:.1f} | Inference: {inference_time*1000:.0f}ms")
            
            # Enhanced border status and violations with orientation info
            border_status = f"{self.border_orientation.upper()} ON" if self.border_enabled else "OFF"
            violation_count = len(violations) if violations else 0
            info_lines.append(f"Border: {border_status} ({self.border_position}%) | Violations: {self.border_violations} | Current: {violation_count}")
            
            # Draw compact overlay
            overlay_height = len(info_lines) * 20 + 10
            overlay = frame.copy()
            cv2.rectangle(overlay, (5, 5), (min(750, frame.shape[1] - 5), overlay_height), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
            
            # Draw text
            y_offset = 20
            for line in info_lines:
                cv2.putText(frame, line, (10, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                y_offset += 20
        
        except Exception as e:
            logger.error(f"Error adding statistics overlay: {e}")
        
        return frame
    
    def reset_statistics(self):
        """Reset all statistics counters including border violations"""
        self.ship_type_counts = {ship_type: 0 for ship_type in self.ship_classes}
        self.person_count = 0
        self.frame_counter = 0
        self.border_violations = 0
        self.last_violations = []
        self.last_detections = {'ships': [], 'persons': []}
    
    def get_statistics_summary(self):
        """Get current statistics summary including enhanced border info"""
        return {
            'ship_type_counts': self.ship_type_counts.copy(),
            'person_count': self.person_count,
            'total_ship_types': len([k for k, v in self.ship_type_counts.items() if v > 0]),
            'detected_classes': list(self.ship_classes),
            'frame_skip': self.frame_skip,
            'border_enabled': self.border_enabled,
            'border_orientation': self.border_orientation,
            'border_violations': self.border_violations,
            'border_position': self.border_position,
            'alert_sensitivity': self.alert_sensitivity
        }
    
    def calculate_fps(self, frame_time):
        """Calculate running average FPS"""
        self.frame_times.append(frame_time)
        if len(self.frame_times) > 1:
            avg_frame_time = sum(self.frame_times) / len(self.frame_times)
            fps = 1.0 / avg_frame_time if avg_frame_time > 0 else 0
            return fps
        return 0

# Utility functions for Django integration

def create_predictor(model_path=None, confidence=0.6):
    """Create and return an optimized predictor instance"""
    try:
        predictor = EnhancedShipPersonPredictor(
            ship_model_path=model_path,
            confidence_threshold=confidence,
            inference_size=640,
            use_half_precision=True
        )
        
        logger.info("Enhanced predictor with flexible border alert system created successfully")
        return predictor
    except Exception as e:
        logger.error(f"Error creating predictor: {e}")
        raise

def get_default_model_path():
    """Get the default custom model path"""
    default_paths = [
        r"C:\Users\haril\Downloads\Track_my_voyage\project\runs\train\fast_ship_detection\weights\best.pt",
        "./models/best.pt",
        "./best.pt"
    ]
    
    for path in default_paths:
        if os.path.exists(path):
            logger.info(f"Found custom model at: {path}")
            return path
    
    logger.warning("No custom model found, will use pretrained model")
    return None

def validate_video_file(file_path):
    """Validate if the file is a valid video"""
    try:
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return False, "Cannot open video file"
        
        # Check if we can read at least one frame
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return False, "Cannot read video frames"
        
        return True, "Valid video file"
    
    except Exception as e:
        return False, f"Error validating video: {str(e)}"

def get_video_info(file_path):
    """Get video file information"""
    try:
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
            return None
        
        info = {
            'fps': int(cap.get(cv2.CAP_PROP_FPS)),
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'total_frames': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'duration': 0
        }
        
        if info['fps'] > 0:
            info['duration'] = info['total_frames'] / info['fps']
        
        cap.release()
        return info
    
    except Exception as e:
        logger.error(f"Error getting video info: {e}")
        return None