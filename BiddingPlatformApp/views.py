from django.http import HttpResponse
from django.core.mail import send_mail
from django.views import View
from django.shortcuts import redirect, render
from django.db.models import Q, Max, Sum
from datetime import timedelta
from django.conf import settings

from BiddingPlatformApp.models import *
from django.utils import timezone 


# Create your views here.

class Loginview(View):
    def get(self,request):
        return render(request,'Login.html')
    def post(self,request):
        username=request.POST['Username'] 
        password=request.POST['Password']
        try:
            user=LoginTable.objects.get(username=username,password=password)
            request.session['LoginTable']=user.id
            if user.usertype=='admin':
                return redirect('admin_home')
            elif user.usertype=='staff':
                return redirect('staff_home')
        except LoginTable.DoesNotExist:
            return render(request,'Login.html',{'error':'invalid username or password'})
        
# class managemerchantview(View):
#     def get(self,request):
#         obj = MerchantTable.objects.all()
#         return render(request,'manage_merchant.html', {'val': obj})

class managemerchantview(View):
    def get(self, request):
        # Get all merchants including their login information
        merchants = MerchantTable.objects.select_related('LOGINID').all()
        return render(request, 'manage_merchant.html', {'val': merchants})
    
class Acceptmerchent(View):
    def get(self,request,id):
        c=MerchantTable.objects.get(id=id)
        c.LOGINID.usertype = "merchant"
        c.LOGINID.save()
        return redirect('/manage_merchant') 
        
    
class RejectMerchand(View):
    def get(self,request,id):
        c=MerchantTable.objects.get(id=id)
        c.LOGINID.usertype = "reject"
        c.LOGINID.save()

        # Send rejection email
        try:
            subject = 'Registration Rejected - Bidding Platform'
            message = f'Dear {c.name},\n\nWe regret to inform you that your registration as a merchant on our Bidding Platform has been rejected by the administrator.\n\nThe Admin Team'
            recipient_list = [c.email_id]
            send_mail(subject, message, settings.EMAIL_HOST_USER, recipient_list)
        except Exception as e:
            print(f"Error sending email: {e}")

        return redirect('/manage_merchant')

class manageuserview(View):
    def get(self,request):
        user=UserTable.objects.all()
        return render(request,'manage_user.html',{'val':user})

# --- Web Implementation for Staff Module ---

class managestaffview(View):
    def get(self, request):
        staff = StaffTable.objects.select_related('LOGINID').all()
        return render(request, 'manage_staff.html', {'val': staff})

class addstaffview(View):
    def get(self, request):
        return render(request, 'add_staff.html')
    def post(self, request):
        try:
            name = request.POST['name']
            email = request.POST['email']
            phone = request.POST['phone']
            address = request.POST['address']
            password = request.POST['password']
            image = request.FILES.get('image')

            # Use email as username
            username = email

            with transaction.atomic():
                login = LoginTable.objects.create(username=username, password=password, usertype='staff')
                StaffTable.objects.create(
                    name=name, email_id=email, phoneno=phone, address=address, LOGINID=login, image=image
                )
            return redirect('manage_staff')
        except Exception as e:
            return render(request, 'add_staff.html', {'error': str(e)})

class editstaffview(View):
    def get(self, request, id):
        staff = StaffTable.objects.get(id=id)
        return render(request, 'edit_staff.html', {'staff': staff})

    def post(self, request, id):
        try:
            staff = StaffTable.objects.get(id=id)
            name = request.POST['name']
            email = request.POST['email']
            phone = request.POST['phone']
            address = request.POST['address']
            image = request.FILES.get('image')

            with transaction.atomic():
                # Update login info (email is username)
                login = staff.LOGINID
                login.username = email
                login.save()

                # Update staff info
                staff.name = name
                staff.email_id = email
                staff.phoneno = phone
                staff.address = address
                if image:
                    staff.image = image
                staff.save()

            return redirect('manage_staff')
        except Exception as e:
            staff = StaffTable.objects.get(id=id)
            return render(request, 'edit_staff.html', {'staff': staff, 'error': str(e)})

class deletestaffview(View):
    def get(self, request, id):
        staff = StaffTable.objects.get(id=id)
        if staff.LOGINID:
            staff.LOGINID.delete()
        staff.delete()
        return redirect('manage_staff')

class assignproductview(View):
    def get(self, request):
        products = ProductTable.objects.filter(status='Pending')
        staff = StaffTable.objects.all()
        assigned_products = ProductTable.objects.filter(status='Assigned')
        return render(request, 'assign_product.html', {
            'products': products,
            'staff': staff,
            'assigned_products': assigned_products
        })
    def post(self, request):
        product_id = request.POST['product_id']
        staff_id = request.POST['staff_id']
        product = ProductTable.objects.get(id=product_id)
        staff = StaffTable.objects.get(id=staff_id)
        product.assigned_staff = staff
        product.status = 'Assigned'
        product.save()
        return redirect('assign_product')

class deleteassignedproductview(View):
    def get(self, request, id):
        try:
            product = ProductTable.objects.get(id=id)
            product.assigned_staff = None
            product.status = 'Pending'
            product.save()
            return redirect('assign_product')
        except Exception as e:
            # You might want to handle this better, maybe with a message
            return redirect('assign_product')

class adminviewapprovedproducts(View):
    def get(self, request):
        products = ProductTable.objects.filter(status='Approved')
        return render(request, 'admin_view_approved_products.html', {'products': products})

class staffverifiedproducts(View):
    def get(self, request):
        if 'LoginTable' not in request.session:
            return redirect('Login')
        user_id = request.session['LoginTable']
        try:
            staff = StaffTable.objects.get(LOGINID=user_id)
            # Find products verified or rejected by this staff member
            products = ProductTable.objects.filter(assigned_staff=staff).filter(status__in=['Verified', 'Approved', 'Rejected', 'Final_Rejected'])
            return render(request, 'staff_verified_products.html', {'products': products})
        except StaffTable.DoesNotExist:
            return redirect('Login')

class adminapproveproductweb(View):
    def get(self, request):
        # Admins should review both 'Verified' products and 'Rejected' products
        products = ProductTable.objects.filter(status__in=['Verified', 'Rejected'])
        return render(request, 'admin_approve_products.html', {'val': products})

class adminapproveproductact(View):
    def get(self, request, id):
        product = ProductTable.objects.get(id=id)
        product.status = 'Approved'
        # Set bidding end date if not set
        if not product.bidding_end_date:
            from django.utils import timezone
            product.bidding_end_date = timezone.now() + timezone.timedelta(days=7)
        product.save()
        return redirect('admin_approve_products')

class adminconfirmrejectionact(View):
    def get(self, request, id):
        product = ProductTable.objects.get(id=id)
        product.status = 'Final_Rejected'
        product.save()
        return redirect('admin_approve_products')

# --- Staff Personal Views ---

class staffhomeview(View):
    def get(self, request):
        login_id = request.session.get('LoginTable')
        if not login_id:
            return redirect('login')
        staff = StaffTable.objects.get(LOGINID=login_id)
        assigned_count = ProductTable.objects.filter(assigned_staff=staff).count()
        verified_count = ProductTable.objects.filter(assigned_staff=staff, status__in=['Verified', 'Approved', 'Rejected', 'Final_Rejected']).count()
        pending_count = ProductTable.objects.filter(assigned_staff=staff, status='Assigned').count()
        return render(request, 'staff_home.html', {
            'staff': staff,
            'assigned_count': assigned_count,
            'verified_count': verified_count,
            'pending_count': pending_count
        })

class staffviewprofile(View):
    def get(self, request):
        login_id = request.session.get('LoginTable')
        staff = StaffTable.objects.get(LOGINID=login_id)
        return render(request, 'staff_view_profile.html', {'staff': staff})

class staffviewassignedproducts(View):
    def get(self, request):
        login_id = request.session.get('LoginTable')
        staff = StaffTable.objects.get(LOGINID=login_id)
        products = ProductTable.objects.filter(assigned_staff=staff, status='Assigned')
        return render(request, 'staff_verify_products.html', {'val': products})

class staffverifyproductweb(View):
    def get(self, request, id):
        product = ProductTable.objects.get(id=id)
        product.status = 'Verified'
        product.save()
        return redirect('staff_view_assigned_products')

class staffrejectproductweb(View):
    def get(self, request, id):
        product = ProductTable.objects.get(id=id)
        return render(request, 'staff_rejection_reason.html', {'product': product})
    
    def post(self, request, id):
        product = ProductTable.objects.get(id=id)
        reason = request.POST.get('reason')
        product.status = 'Rejected'
        product.rejection_reason = reason
        product.save()
        return redirect('staff_view_assigned_products')

# class manageproductview(View):
#     def get(self,request):
#         obj = ProductTable.objects.all()
#         return render(request,'manage_product.html',{'val': obj})

class manageproductview(View):
    def get(self, request):
        obj = ProductTable.objects.select_related('MERCHANTID').all()
        return render(request, 'manage_product.html', {'val': obj})
    
# class viewbiddinghistoryview(View):
#     def get(self,request):
#         obj = BiddingTable.objects.all()
#         return render(request,'view_bidding_history.html',{'val': obj})

class viewbiddinghistoryview(View):
    def get(self, request):
        # Use select_related to optimize database queries
        obj = BiddingTable.objects.select_related('USERID', 'PRODUCTID', 'PRODUCTID__MERCHANTID').all().order_by('-dateandtime')
        return render(request, 'view_bidding_history.html', {'val': obj})

class viewcomplaintsview(View):
    def get(self, request):
        # Get both user and merchant complaints with optimized queries
        user_complaints = ComplaintTable.objects.select_related('USERID').all()
        merchant_complaints = MerchantComplaintTable.objects.select_related('MERCHANTID').all().order_by('-created_at')
        
        context = {
            'user_complaints': user_complaints,
            'merchant_complaints': merchant_complaints,
        }
        return render(request, 'view_complaints.html', context)
    
class ReplyUserComplaintView(View):
    def post(self, request, id):
        complaint = ComplaintTable.objects.get(id=id)
        reply_text = request.POST.get('reply')
        complaint.reply = reply_text
        complaint.save()
        return redirect('/view_complaints')

class ReplyMerchantComplaintView(View):
    def post(self, request, id):
        complaint = MerchantComplaintTable.objects.get(id=id)
        reply_text = request.POST.get('reply')
        complaint.reply = reply_text
        complaint.save()
        return redirect('/view_complaints')
    

# class viewtransactionview(View):
#     def get(self,request):
#         obj = TransactionTable.objects.all()
#         return render(request,'view_transaction.html',{'val': obj})

from django.db.models import Sum as DjangoSum 

class viewtransactionview(View):
    def get(self, request):
        # Use select_related to optimize database queries and get related data
        obj = TransactionTable.objects.select_related(
            'BIDDINGID', 
            'BIDDINGID__USERID', 
            'BIDDINGID__PRODUCTID',
            'BIDDINGID__PRODUCTID__MERCHANTID'
        ).all().order_by('-dateandtime')
        
        # Manual calculation to avoid import conflicts
        total_revenue = 0
        success_count = 0
        
        for transaction in obj:
            if transaction.amount and transaction.payment_status == 'Completed':
                total_revenue += transaction.amount
                success_count += 1
        
        # Count total transactions
        total_count = TransactionTable.objects.count()
        
        context = {
            'val': obj,
            'total_revenue': total_revenue,
            'success_count': success_count,
            'total_count': total_count,
        }
        return render(request, 'view_transaction.html', context)

class Logoutview(View):
    def get(self,request):
        return HttpResponse('''<script>alert("Logged out successfully");window.location="/"</script>''')

# import logging
class adminhomeview(View):
    def get(self, request):
        try:
            # Debug: Print to console and log file
            print("=== ADMIN HOME DEBUG START ===")
            # logger.info("Admin home view accessed")
            
            # Calculate real statistics from database
            total_merchants = MerchantTable.objects.count()
            print(f'total merchants: {total_merchants}')
            
            total_users = UserTable.objects.count()
            print(f'total users: {total_users}')
            
            total_products = ProductTable.objects.count()
            print(f'total products: {total_products}')
            
            # Debug: Check if we have any data at all
            all_merchants = list(MerchantTable.objects.all()[:5])
            print(f"First 5 merchants: {[str(m) for m in all_merchants]}")
            
            all_users = list(UserTable.objects.all()[:5])
            print(f"First 5 users: {[str(u) for u in all_users]}")
            
            all_products = list(ProductTable.objects.all()[:5])
            print(f"First 5 products: {[str(p) for p in all_products]}")
            
            # Fix for active products - try different approaches
            try:
                # Method 1: Using Q objects (if import works)
                active_products = ProductTable.objects.filter(
                    Q(bidding_end_date__isnull=True) | 
                    Q(bidding_end_date__gt=timezone.now())
                ).count()
            except Exception as e:
                print(f"Q object method failed: {e}")
                # Method 2: Alternative without Q objects
                active_products = ProductTable.objects.filter(
                    bidding_end_date__isnull=True
                ).count() + ProductTable.objects.filter(
                    bidding_end_date__gt=timezone.now()
                ).count()
            
            print(f'active products: {active_products}')
            
            # Debug transaction data
            all_transactions = list(TransactionTable.objects.all()[:5])
            print(f"First 5 transactions: {[str(t) for t in all_transactions]}")
            
            # Check transaction status values
            status_values = TransactionTable.objects.values_list('payment_status', flat=True).distinct()
            print(f"Available payment_status values: {list(status_values)}")
            
            # Calculate total revenue from successful transactions
            # Try different status values
            total_revenue = 0
            for status in ['Success', 'success', 'SUCCESS', 'completed', 'Completed']:
                revenue = TransactionTable.objects.filter(
                    payment_status=status
                ).aggregate(total=Sum('amount'))['total'] or 0
                if revenue > 0:
                    total_revenue = revenue
                    print(f"Found revenue with status '{status}': {total_revenue}")
                    break
            
            print(f'total revenue: {total_revenue}')
            
            # Calculate today's revenue
            today = timezone.now().date()
            print(f"Today's date: {today}")
            
            today_revenue = 0
            for status in ['Success', 'success', 'SUCCESS', 'completed', 'Completed']:
                revenue = TransactionTable.objects.filter(
                    dateandtime__date=today,
                    payment_status=status
                ).aggregate(total=Sum('amount'))['total'] or 0
                if revenue > 0:
                    today_revenue = revenue
                    break
            
            print(f'today revenue: {today_revenue}')
            
            # Get pending complaints count
            from django.db.models import Q
            pending_complaints = ComplaintTable.objects.filter(Q(reply__isnull=True) | Q(reply__exact='')).count()
            pending_merchant_complaints = MerchantComplaintTable.objects.filter(Q(reply__isnull=True) | Q(reply__exact='')).count()
            total_pending_complaints = pending_complaints + pending_merchant_complaints
            print(f'total pending complaints: {total_pending_complaints}')
            
            # Get total bids count
            total_bids = BiddingTable.objects.count()
            print(f'total bids: {total_bids}')
            
            # Get today's bids
            today_bids = BiddingTable.objects.filter(dateandtime__date=today).count()
            print(f'today bids: {today_bids}')
            
            # Debug merchant approval
            usertype_values = MerchantTable.objects.values_list('LOGINID__usertype', flat=True).distinct()
            print(f"Available usertype values: {list(usertype_values)}")
            
            # Get merchants pending approval - try different field names
            pending_merchants = 0
            for usertype in ['pending', 'Pending', 'PENDING']:
                count = MerchantTable.objects.filter(LOGINID__usertype=usertype).count()
                if count > 0:
                    pending_merchants = count
                    break
            
            print(f'pending merchants: {pending_merchants}')
            
            # Get recent activities
            recent_bids = list(BiddingTable.objects.select_related('USERID', 'PRODUCTID').order_by('-dateandtime')[:5])
            recent_transactions = list(TransactionTable.objects.select_related('BIDDINGID').filter(
                payment_status__in=['Success', 'success', 'SUCCESS', 'completed', 'Completed']
            ).order_by('-dateandtime')[:5])
            
            print(f"Recent bids count: {len(recent_bids)}")
            print(f"Recent transactions count: {len(recent_transactions)}")
            
            # Debug: Print recent bids details
            for bid in recent_bids:
                print(f"Bid: {bid.USERID} bid {bid.price} on {bid.PRODUCTID}")
            
            print("=== ADMIN HOME DEBUG END ===")
            
            context = {
                'total_merchants': total_merchants,
                'total_users': total_users,
                'total_products': total_products,
                'active_products': active_products,
                'total_revenue': total_revenue,
                'today_revenue': today_revenue,
                'total_pending_complaints': total_pending_complaints,
                'total_bids': total_bids,
                'today_bids': today_bids,
                'pending_merchants': pending_merchants,

                'total_staff': StaffTable.objects.count(),

                'recent_bids': recent_bids,
                'recent_transactions': recent_transactions,
            }
            
            return render(request, 'admin_home.html', context)
            
        except Exception as e:
            print(f"ERROR in adminhomeview: {e}")
            import traceback
            traceback.print_exc()
            
            # Return a basic context even if there's an error
            context = {
                'total_merchants': MerchantTable.objects.count(),
                'total_users': UserTable.objects.count(),
                'total_products': ProductTable.objects.count(),
                'active_products': 0,
                'total_revenue': 0,
                'today_revenue': 0,
                'total_pending_complaints': 0,
                'total_bids': BiddingTable.objects.count(),
                'today_bids': 0,
                'pending_merchants': 0,
                'recent_bids': [],
                'recent_transactions': [],
            }
            return render(request, 'admin_home.html', context)
############################################################################################

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db import transaction, models
from django.db.models import Q
from .models import LoginTable, UserTable, StaffTable, ProductTable, BiddingTable
from .serializers import BiddingHistorySerializer, BiddingTableDetailSerializer, LoginSerializer, MerchantTableCreateSerializer, MerchantTableSerializer, ProductTableCreateSerializer, ProductTableSerializer, UserTableCreateSerializer, UserTableSerializer, StaffTableSerializer

class UserRegistrationAPIView(APIView):
    
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    
    def post(self, request, *args, **kwargs):
        
        # Check if username already exists
        username = request.data.get('username')
        if username and LoginTable.objects.filter(username=username).exists():
            return Response(
                {
                    'status': 'error',
                    'message': 'Username already exists',
                    'errors': {'username': ['This username is already taken']}
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if email already exists
        email_id = request.data.get('email_id')
        if email_id and UserTable.objects.filter(email_id=email_id).exists():
            return Response(
                {
                    'status': 'error',
                    'message': 'Email already registered',
                    'errors': {'email_id': ['This email is already registered']}
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate and create user
        serializer = UserTableCreateSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                # Use transaction to ensure both login and user are created together
                with transaction.atomic():
                    user = serializer.save()
                    
                    # Return user data with login info
                    response_serializer = UserTableSerializer(user)
                    
                    return Response(
                        {
                            'status': 'success',
                            'message': 'User registered successfully',
                            'data': response_serializer.data,
                            'login_id': user.LOGINID.id,
                            'usertype': user.LOGINID.usertype
                        },
                        status=status.HTTP_201_CREATED
                    )
            
            except Exception as e:
                return Response(
                    {
                        'status': 'error',
                        'message': 'Failed to register user',
                        'errors': str(e)
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        return Response(
            {
                'status': 'error',
                'message': 'Validation failed',
                'errors': serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )


class LoginAPIView(APIView):    
    def post(self, request):
        
        try:
            serializer = LoginSerializer(data=request.data)
            
            if serializer.is_valid():
                # Get validated data
                username = serializer.validated_data['username']
                login_id = serializer.validated_data['login_id']
                usertype = serializer.validated_data['usertype']
                
                # Get additional user data based on user type
                user_data = self._get_user_data(usertype, login_id)
                
                return Response({
                    'status': 'success',
                    'message': 'Login successful',
                    'login_id': login_id,
                    'usertype': usertype,
                    'user_data': user_data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'status': 'error',
                    'message': 'Invalid credentials',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Login failed',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_user_data(self, usertype, login_id):
        """Get user data based on user type"""
        user_data = {}
        
        if usertype == 'user':
            try:
                user = UserTable.objects.get(LOGINID__id=login_id)
                user_data = {
                    'user_id': user.id,
                    'name': user.name,
                    'email': user.email_id,
                    'phone': user.phoneno,
                    'address': user.address,
                }
            except UserTable.DoesNotExist:
                pass
        elif usertype == 'merchant':
            try:
                merchant = MerchantTable.objects.get(LOGINID__id=login_id)
                user_data = {
                    'merchant_id': merchant.id,
                    'name': merchant.name,
                    'email': merchant.email_id,
                    'phone': merchant.phoneno,
                    'address': merchant.address,
                }
            except MerchantTable.DoesNotExist:
                pass
                
        return user_data
    
class UserProfileAPIView(APIView):
    def get(self, request):
        login_id = request.GET.get('login_id')
        try:
            print("--------------------------------------------------------------------->",login_id)
            user = UserTable.objects.get(LOGINID__id=login_id)
            serializer = UserTableSerializer(user)
            return Response({'status': 'success', 'data': serializer.data})
        except UserTable.DoesNotExist:
            return Response({'status': 'error', 'message': 'User not found'}, status=404)

    def put(self, request):
        login_id = request.data.get('login_id')
        try:
            user = UserTable.objects.get(LOGINID__id=login_id)
            serializer = UserTableSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({'status': 'success', 'message': 'Profile updated'})
            return Response({'status': 'error', 'errors': serializer.errors}, status=400)
        except UserTable.DoesNotExist:
            return Response({'status': 'error', 'message': 'User not found'}, status=404)
        

class UploadImageAPIView(APIView):
    def post(self, request, user_type):
        login_id = request.data.get('login_id')
        image = request.FILES.get('image')
        
        if not image:
            return Response({'status': 'error', 'message': 'No image provided'}, status=400)
        
        try:
            if user_type == 'user':
                user = UserTable.objects.get(LOGINID=login_id)
                user.image = image
                user.save()
            elif user_type == 'merchant':
                merchant = MerchantTable.objects.get(LOGINID=login_id)
                merchant.image = image
                merchant.save()
            else:
                return Response({'status': 'error', 'message': 'Invalid user type'}, status=400)
            
            return Response({'status': 'success', 'message': 'Image uploaded'})
        except (UserTable.DoesNotExist, MerchantTable.DoesNotExist):
            return Response({'status': 'error', 'message': 'User not found'}, status=404)
        
class MerchantRegistrationAPIView(APIView):
    """
    API endpoint for merchant registration
    """
    
    def post(self, request):
        """
        Handle merchant registration with file upload
        """
        try:
            with transaction.atomic():
                # Prepare data for serializer
                data = request.data.copy()
                
                # Use username from request or generate from email
                if 'username' not in data or not data['username']:
                    data['username'] = data.get('email_id', '').split('@')[0]
                
                serializer = MerchantTableCreateSerializer(data=data)
                
                if serializer.is_valid():
                    merchant = serializer.save()
                    
                    return Response({
                        'status': 'success',
                        'message': 'Merchant registered successfully',
                        'merchant_id': merchant.id,
                        'login_id': merchant.LOGINID.id,
                        'username': merchant.LOGINID.username
                    }, status=status.HTTP_201_CREATED)
                else:
                    return Response({
                        'status': 'error',
                        'message': 'Registration failed',
                        'errors': serializer.errors
                    }, status=status.HTTP_400_BAD_REQUEST)
                    
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Registration failed',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class MerchantProfileAPIView(APIView):
    """
    API endpoint for merchant profile operations
    """
    
    def get(self, request):
        """
        Get merchant profile details
        """
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error', 
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            serializer = MerchantTableSerializer(merchant)
            
            return Response({
                'status': 'success',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch merchant profile',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request):
        """
        Update merchant profile details
        """
        try:
            login_id = request.data.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Update fields
            update_fields = ['name', 'email_id', 'phoneno', 'address', 'acdetails']
            for field in update_fields:
                if field in request.data and request.data[field] is not None:
                    setattr(merchant, field, request.data[field])
            
            merchant.save()
            
            serializer = MerchantTableSerializer(merchant)
            return Response({
                'status': 'success',
                'message': 'Profile updated successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update profile',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MerchantImageUploadAPIView(APIView):
    def post(self, request):
        """
        Upload merchant business logo
        """
        try:
            login_id = request.data.get('login_id')
            image = request.FILES.get('image')
            
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            if not image:
                return Response({
                    'status': 'error',
                    'message': 'No image provided'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Delete old image if exists
            if merchant.image:
                merchant.image.delete(save=False)
            
            # Save new image
            merchant.image = image
            merchant.save()
            
            return Response({
                'status': 'success',
                'message': 'Image uploaded successfully',
                'image_url': merchant.image.url if merchant.image else None
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to upload image',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class ProductAPIView(APIView):
    
    def get(self, request, product_id=None):
        """
        Get product details
        """
        try:
            if not product_id:
                return Response({
                    'status': 'error',
                    'message': 'Product ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)
                
            product = ProductTable.objects.get(id=product_id)
            serializer = ProductTableSerializer(product)
            
            return Response({
                'status': 'success',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch product',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            serializer = ProductTableCreateSerializer(data=request.data)
            
            if serializer.is_valid():
                product = serializer.save()
                
                # Use the corrected serializer
                response_serializer = ProductTableSerializer(product)
                
                return Response({
                    'status': 'success',
                    'message': 'Product created successfully',
                    'data': response_serializer.data
                }, status=status.HTTP_201_CREATED)
            else:
                print(f"=== PRODUCT CREATION VALIDATION ERROR ===")
                print(f"Errors: {serializer.errors}")
                print(f"Request data: {request.data}")
                return Response({
                    'status': 'error',
                    'message': 'Invalid product data',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            print(f"Error in ProductAPIView: {str(e)}")
            return Response({
                'status': 'error',
                'message': 'Failed to create product',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    def delete(self, request, product_id):
        """
        Delete a product
        """
        try:
            product = ProductTable.objects.get(id=product_id)
            
            # Delete product image if exists
            if product.image:
                product.image.delete(save=False)
            
            product.delete()
            
            return Response({
                'status': 'success',
                'message': 'Product deleted successfully'
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to delete product',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ProductDetailAPIView(APIView):
    """
    API endpoint for product detail operations
    """
    
    def get(self, request, product_id):
        """
        Get product details
        """
        try:
            product = ProductTable.objects.get(id=product_id)
            serializer = ProductTableSerializer(product)
            
            return Response({
                'status': 'success',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, product_id):
        """
        Update product details
        """
        try:
            product = ProductTable.objects.get(id=product_id)
            serializer = ProductTableSerializer(product, data=request.data, partial=True)
            
            if serializer.is_valid():
                serializer.save()
                return Response({
                    'status': 'success',
                    'message': 'Product updated successfully',
                    'data': serializer.data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'status': 'error',
                    'message': 'Invalid product data',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update product',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MerchantProductsAPIView(APIView):
    """
    API endpoint to get merchant's products
    """
    
    def get(self, request):
        """
        Get all products for a specific merchant
        """
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Get all products for this merchant
            products = ProductTable.objects.filter(MERCHANTID=merchant)
            serializer = ProductTableSerializer(products, many=True)
            
            return Response({
                'status': 'success',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch products',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class ProductBidsAPIView(APIView):
    """
    API endpoint to get all bids for a specific product
    """
    
    def get(self, request, product_id):
        try:
            # Get all bids for this product, ordered by price (highest first)
            bids = BiddingTable.objects.filter(PRODUCTID=product_id).order_by('-price')
            serializer = BiddingTableDetailSerializer(bids, many=True)
            
            # Get highest bid
            highest_bid = bids.first()
            highest_bid_data = BiddingTableDetailSerializer(highest_bid).data if highest_bid else None
            
            return Response({
                'status': 'success',
                'data': serializer.data,
                'highest_bid': highest_bid_data,
                'total_bids': bids.count()
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bids',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MerchantProductsBidsAPIView(APIView):
    """
    API endpoint to get all bids for merchant's products
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant's products
            from .models import MerchantTable
            merchant = MerchantTable.objects.get(LOGINID=login_id)
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            
            # Get all bids for merchant's products
            bids = BiddingTable.objects.filter(PRODUCTID__in=merchant_products).order_by('-dateandtime')
            serializer = BiddingTableDetailSerializer(bids, many=True)
            
            return Response({
                'status': 'success',
                'data': serializer.data,
                'total_bids': bids.count()
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bids',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UpdateBidStatusAPIView(APIView):
   
    def put(self, request, bid_id):
        try:
            status_value = request.data.get('status')
            
            if status_value not in ['Accepted', 'Rejected', 'Active']:
                return Response({
                    'status': 'error',
                    'message': 'Invalid status'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            bid = BiddingTable.objects.get(id=bid_id)
            bid.status = status_value
            bid.save()
            
            serializer = BiddingTableDetailSerializer(bid)
            
            return Response({
                'status': 'success',
                'message': f'Bid {status_value.lower()} successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except BiddingTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Bid not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update bid status',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class MerchantBiddingHistoryAPIView(APIView):
    """
    API endpoint to get merchant's bidding history
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            print(f"Received login_id for merchant bidding history: {login_id}")
            
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            try:
                merchant = MerchantTable.objects.get(LOGINID=login_id)
                print(f"Found merchant: {merchant.name}")
            except MerchantTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Merchant not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Get all products for this merchant
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            print(f"Found {merchant_products.count()} products for merchant")
            
            # Get bidding history for merchant's products
            bidding_history = []
            
            for product in merchant_products:
                print(f"Processing product: {product.name}")
                # Get all bids for this product
                product_bids = BiddingTable.objects.filter(PRODUCTID=product)
                
                if product_bids.exists():
                    # Calculate product statistics
                    total_bids = product_bids.count()
                    
                    # Get highest bid using order_by instead of aggregate
                    highest_bid_obj = product_bids.order_by('-price').first()
                    highest_bid = highest_bid_obj.price if highest_bid_obj else product.price
                    
                    print(f"Product {product.name}: {total_bids} bids, highest: {highest_bid}")
                    
                    # Determine product_status based on dates
                    product_status = self._get_product_status(product)
                    
                    # Get first and last bid dates safely
                    try:
                        first_bid = product_bids.earliest('dateandtime') if product_bids.exists() else None
                        last_bid = product_bids.latest('dateandtime') if product_bids.exists() else None
                    except Exception as e:
                        print(f"Error getting bid dates: {str(e)}")
                        first_bid = None
                        last_bid = None
                    
                    bidding_history.append({
                        'product_id': product.id,
                        'product_name': product.name,
                        'product_image': product.image.url if product.image else None,
                        'product_details': product.productdetails,
                        'starting_price': product.price,
                        'highest_bid': highest_bid,
                        'total_bids': total_bids,
                        'status': product_status,
                        'first_bid_date': first_bid.dateandtime.isoformat() if first_bid and first_bid.dateandtime else None,
                        'last_bid_date': last_bid.dateandtime.isoformat() if last_bid and last_bid.dateandtime else None,
                    })
                else:
                    # Include products with no bids
                    print(f"Product {product.name}: No bids")
                    bidding_history.append({
                        'product_id': product.id,
                        'product_name': product.name,
                        'product_image': product.image.url if product.image else None,
                        'product_details': product.productdetails,
                        'starting_price': product.price,
                        'highest_bid': product.price,
                        'total_bids': 0,
                        'status': 'No Bids',
                        'first_bid_date': None,
                        'last_bid_date': None,
                    })
            
            return Response({
                'status': 'success',
                'data': bidding_history,
                'total_products': len(bidding_history)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in MerchantBiddingHistoryAPIView: {str(e)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bidding history',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_product_status(self, product):
        """
        Determine product status based on bidding activity
        """
        try:
            # Check for recent bids (last 7 days)
            recent_bids = BiddingTable.objects.filter(
                PRODUCTID=product,
                dateandtime__gte=timezone.now() - timedelta(days=7)
            )
            
            if recent_bids.exists():
                return 'Active'
            else:
                # Check if there were any bids at all
                has_any_bids = BiddingTable.objects.filter(PRODUCTID=product).exists()
                return 'Closed' if has_any_bids else 'No Bids'
        except Exception as e:
            print(f"Error in _get_product_status: {str(e)}")
            return 'Unknown'

class ProductBiddingDetailsAPIView(APIView):
    """
    API endpoint to get detailed bidding information for a specific product
    """
    
    def get(self, request, product_id):
        try:
            # Get product
            product = ProductTable.objects.get(id=product_id)
            
            # Get all bids for this product, ordered by price (highest first)
            bids = BiddingTable.objects.filter(PRODUCTID=product_id).order_by('-price')
            
            # Calculate bidding statistics
            total_bids = bids.count()
            highest_bid = bids.first() if bids.exists() else None
            lowest_bid = bids.last() if bids.exists() else None
            
            # Get bidder information
            bid_details = []
            for bid in bids:
                bid_details.append({
                    'bid_id': bid.id,
                    'user_name': bid.USERID.name,
                    'user_email': bid.USERID.email_id,
                    'bid_amount': bid.price,
                    'bid_time': bid.dateandtime,
                    'status': bid.status,
                })
            
            return Response({
                'status': 'success',
                'product_info': {
                    'id': product.id,
                    'name': product.name,
                    'image': product.image.url if product.image else None,
                    'starting_price': product.price,
                    'product_details': product.productdetails,
                },
                'bidding_stats': {
                    'total_bids': total_bids,
                    'highest_bid': highest_bid.price if highest_bid else product.price,
                    'lowest_bid': lowest_bid.price if lowest_bid else product.price,
                    'highest_bidder': highest_bid.USERID.name if highest_bid else None,
                    'bidding_started': bids.earliest('dateandtime').dateandtime if bids.exists() else None,
                    'last_bid_time': bids.latest('dateandtime').dateandtime if bids.exists() else None,
                },
                'bid_details': bid_details
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bidding details',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ProductBidsAPIView(APIView):
    """
    API endpoint to get all bids for a specific product (using serializer)
    """
    
    def get(self, request, product_id):
        try:
            print(f"=== GETTING BIDS FOR PRODUCT {product_id} ===")
            
            # Check if product exists
            try:
                product = ProductTable.objects.get(id=product_id)
            except ProductTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Product not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get all bids for this product, ordered by price (highest first)
            bids = BiddingTable.objects.filter(PRODUCTID=product_id).order_by('-price')
            total_bids = bids.count()
            print(f"Found {total_bids} bids for product {product_id}")
            
            # Always show all bids — this endpoint is used by merchants to manage bids.
            # Sealed-bid privacy (hiding bids from competing users) is enforced
            # in ActiveProductsAPIView, not here.
            is_sealed = getattr(product, 'is_sealed', False)
            serializer = BiddingTableDetailSerializer(bids, many=True)
            serializer_data = serializer.data
            
            highest_bid = bids.first()
            highest_bid_data = BiddingTableDetailSerializer(highest_bid).data if highest_bid else None
            
            print(f"Returning {total_bids} bids for product {product_id} (is_sealed={is_sealed})")
            
            return Response({
                'status': 'success',
                'data': serializer_data,
                'highest_bid': highest_bid_data,
                'total_bids': total_bids,
                'product_info': {
                    'id': product.id,
                    'name': product.name,
                    'starting_price': product.price,
                    'bidding_end_date': product.bidding_end_date,
                    'is_sealed': is_sealed
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in ProductBidsAPIView: {str(e)}")
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bids',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MerchantBiddingStatisticsAPIView(APIView):
    """
    API endpoint to get merchant's overall bidding statistics
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            print(f"Received login_id for merchant statistics: {login_id}")
            
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            try:
                merchant = MerchantTable.objects.get(LOGINID=login_id)
                print(f"Found merchant: {merchant.name}")
            except MerchantTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Merchant not found'
                }, status=status.HTTP_404_NOT_FOUND)

            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            print(f"Found {merchant_products.count()} products for merchant")
            
            # Calculate overall statistics
            total_products = merchant_products.count()
            active_products = 0
            closed_products = 0
            no_bid_products = 0
            total_bids = 0
            total_revenue = 0
            
            for product in merchant_products:
                product_bids = BiddingTable.objects.filter(PRODUCTID=product)
                product_bid_count = product_bids.count()
                total_bids += product_bid_count
                
                print(f"Product {product.name}: {product_bid_count} bids")
                
                if product_bids.exists():
                    # Get highest bid using order_by instead of aggregate
                    highest_bid_obj = product_bids.order_by('-price').first()
                    highest_bid = highest_bid_obj.price if highest_bid_obj else product.price
                    total_revenue += highest_bid
                    
                    print(f"Product {product.name}: highest bid = {highest_bid}")
                    
                    # Check if product is active (has bids in last 7 days)
                    try:
                        recent_bids = product_bids.filter(
                            dateandtime__gte=timezone.now() - timedelta(days=7)
                        )
                        if recent_bids.exists():
                            active_products += 1
                            print(f"Product {product.name}: Active")
                        else:
                            closed_products += 1
                            print(f"Product {product.name}: Closed")
                    except Exception as e:
                        print(f"Error checking recent bids for product {product.name}: {str(e)}")
                        closed_products += 1
                else:
                    no_bid_products += 1
                    print(f"Product {product.name}: No bids")
            
            # Calculate averages safely
            average_bids = total_bids / total_products if total_products > 0 else 0
            
            statistics = {
                'total_products': total_products,
                'active_products': active_products,
                'closed_products': closed_products,
                'no_bid_products': no_bid_products,
                'total_bids': total_bids,
                'total_revenue': total_revenue,
                'average_bids_per_product': round(average_bids, 2),
            }
            
            print(f"Final statistics: {statistics}")
            
            return Response({
                'status': 'success',
                'statistics': statistics
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in MerchantBiddingStatisticsAPIView: {str(e)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            return Response({
                'status': 'error',
                'message': 'Failed to fetch statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class MerchantWinnersLogAPIView(APIView):
    """
    API endpoint to get merchant's winners log
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Get all products for this merchant
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            
            # Get winners for merchant's products (highest bid for each product)
            winners_log = []
            
            for product in merchant_products:
                # Get the highest bid for this product
                highest_bid = BiddingTable.objects.filter(
                    PRODUCTID=product
                ).order_by('-price').first()
                
                if highest_bid:
                    # Check if there's a transaction for this bid
                    transaction = TransactionTable.objects.filter(BIDDINGID=highest_bid).first()
                    
                    # Determine payment status
                    payment_status = 'Paid' if transaction else 'Pending'
                    
                    # Determine delivery status (you might want to add a delivery field to your model)
                    delivery_status = self._get_delivery_status(highest_bid)
                    
                    winners_log.append({
                        'product_id': product.id,
                        'product_name': product.name,
                        'product_image': product.image.url if product.image else None,
                        'winner_id': highest_bid.USERID.id,
                        'winner_name': highest_bid.USERID.name,
                        'winner_email': highest_bid.USERID.email_id,
                        'winner_phone': highest_bid.USERID.phoneno,
                        'winning_bid': highest_bid.price,
                        'bid_date': highest_bid.dateandtime,
                        'payment_status': payment_status,
                        'delivery_status': delivery_status,
                        'transaction_id': transaction.TransactionID if transaction else None,
                        'transaction_date': transaction.dateandtime if transaction else None,
                    })
            
            return Response({
                'status': 'success',
                'data': winners_log,
                'total_winners': len(winners_log)
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch winners log',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_delivery_status(self, bid):
        """
        Determine delivery status based on transaction and time
        You might want to add a delivery tracking system to your model
        """
        transaction = TransactionTable.objects.filter(BIDDINGID=bid).first()
        
        if not transaction:
            return 'Not Shipped'
        
        # Simple logic based on transaction date
        from django.utils import timezone
        days_since_transaction = (timezone.now() - transaction.dateandtime).days
        
        if days_since_transaction < 2:
            return 'Processing'
        elif days_since_transaction < 5:
            return 'In Transit'
        elif days_since_transaction >= 5:
            return 'Delivered'
        else:
            return 'Not Shipped'


class UpdateDeliveryStatusAPIView(APIView):
    """
    API endpoint to update delivery status
    """
    
    def put(self, request, bid_id):
        try:
            # In a real implementation, you might want to add a DeliveryTable
            # For now, we'll return success but you should store this in your database
            delivery_status = request.data.get('delivery_status')
            
            if delivery_status not in ['Not Shipped', 'Processing', 'In Transit', 'Delivered']:
                return Response({
                    'status': 'error',
                    'message': 'Invalid delivery status'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Here you would update the delivery status in your database
            # For example, if you had a DeliveryTable:
            # delivery, created = DeliveryTable.objects.update_or_create(
            #     BIDDINGID_id=bid_id,
            #     defaults={'status': delivery_status}
            # )
            
            return Response({
                'status': 'success',
                'message': f'Delivery status updated to {delivery_status}'
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update delivery status',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class WinnersStatisticsAPIView(APIView):
    """
    API endpoint to get winners statistics
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            
            # Calculate statistics
            total_products = merchant_products.count()
            products_with_winners = 0
            total_revenue = 0
            paid_winners = 0
            delivered_winners = 0
            
            for product in merchant_products:
                highest_bid = BiddingTable.objects.filter(
                    PRODUCTID=product
                ).order_by('-price').first()
                
                if highest_bid:
                    products_with_winners += 1
                    total_revenue += highest_bid.price
                    
                    transaction = TransactionTable.objects.filter(BIDDINGID=highest_bid).first()
                    if transaction:
                        paid_winners += 1
            
            return Response({
                'status': 'success',
                'statistics': {
                    'total_products': total_products,
                    'products_with_winners': products_with_winners,
                    'products_without_winners': total_products - products_with_winners,
                    'total_revenue': total_revenue,
                    'paid_winners': paid_winners,
                    'pending_payments': products_with_winners - paid_winners,
                }
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MerchantTransactionsAPIView(APIView):
    """
    API endpoint to get merchant's transactions
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Get all products for this merchant
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            
            # Get transactions for merchant's products
            transactions = []
            
            for product in merchant_products:
                # Get the winning bid for this product
                winning_bid = BiddingTable.objects.filter(
                    PRODUCTID=product
                ).order_by('-price').first()
                
                if winning_bid:
                    # Get transaction for this winning bid
                    transaction = TransactionTable.objects.filter(BIDDINGID=winning_bid).first()
                    
                    if transaction:
                        transactions.append({
                            'transaction_id': transaction.TransactionID,
                            'bidding_id': winning_bid.id,
                            'product_id': product.id,
                            'product_name': product.name,
                            'buyer_id': winning_bid.USERID.id,
                            'buyer_name': winning_bid.USERID.name,
                            'buyer_email': winning_bid.USERID.email_id,
                            'buyer_phone': winning_bid.USERID.phoneno,
                            'amount': winning_bid.price,
                            'transaction_date': transaction.dateandtime,
                            'status': 'Completed',
                            'payment_method': 'Online Payment',
                        })
                    else:
                        # No transaction yet, but there's a winning bid
                        transactions.append({
                            'transaction_id': None,
                            'bidding_id': winning_bid.id,
                            'product_id': product.id,
                            'product_name': product.name,
                            'buyer_id': winning_bid.USERID.id,
                            'buyer_name': winning_bid.USERID.name,
                            'buyer_email': winning_bid.USERID.email_id,
                            'buyer_phone': winning_bid.USERID.phoneno,
                            'amount': winning_bid.price,
                            'transaction_date': None,
                            'status': 'Pending',
                            'payment_method': 'Not Processed',
                        })
            
            return Response({
                'status': 'success',
                'data': transactions,
                'total_transactions': len(transactions)
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch transactions',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TransactionStatisticsAPIView(APIView):
    """
    API endpoint to get merchant's transaction statistics
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            
            # Calculate statistics
            total_earnings = 0
            completed_transactions = 0
            pending_transactions = 0
            
            for product in merchant_products:
                winning_bid = BiddingTable.objects.filter(
                    PRODUCTID=product
                ).order_by('-price').first()
                
                if winning_bid:
                    transaction = TransactionTable.objects.filter(BIDDINGID=winning_bid).first()
                    
                    if transaction:
                        total_earnings += winning_bid.price
                        completed_transactions += 1
                    else:
                        pending_transactions += 1
            
            return Response({
                'status': 'success',
                'statistics': {
                    'total_earnings': total_earnings,
                    'completed_transactions': completed_transactions,
                    'pending_transactions': pending_transactions,
                    'total_transactions': completed_transactions + pending_transactions,
                    'average_transaction_value': total_earnings / completed_transactions if completed_transactions > 0 else 0,
                }
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CreateTransactionAPIView(APIView):
    """
    API endpoint to create a transaction for a winning bid
    """
    
    def post(self, request):
        try:
            bidding_id = request.data.get('bidding_id')
            transaction_id = request.data.get('transaction_id')
            
            if not all([bidding_id, transaction_id]):
                return Response({
                    'status': 'error',
                    'message': 'Bidding ID and Transaction ID are required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get the winning bid
            winning_bid = BiddingTable.objects.get(id=bidding_id)
            
            # Check if transaction already exists
            if TransactionTable.objects.filter(BIDDINGID=winning_bid).exists():
                return Response({
                    'status': 'error',
                    'message': 'Transaction already exists for this bid'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create transaction
            transaction = TransactionTable.objects.create(
                BIDDINGID=winning_bid,
                TransactionID=transaction_id,
                dateandtime=timezone.now()
            )
            
            return Response({
                'status': 'success',
                'message': 'Transaction created successfully',
                'transaction_id': transaction.TransactionID,
                'transaction_date': transaction.dateandtime
            }, status=status.HTTP_201_CREATED)
            
        except BiddingTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Bid not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to create transaction',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class MonthlyEarningsAPIView(APIView):
    """
    Simple API endpoint to get monthly earnings
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Get all completed transactions for this merchant
            completed_transactions = []
            merchant_products = ProductTable.objects.filter(MERCHANTID=merchant)
            
            for product in merchant_products:
                winning_bid = BiddingTable.objects.filter(PRODUCTID=product).order_by('-price').first()
                if winning_bid:
                    transaction = TransactionTable.objects.filter(BIDDINGID=winning_bid).first()
                    if transaction:
                        completed_transactions.append({
                            'amount': winning_bid.price,
                            'date': transaction.dateandtime
                        })
            
            # Group by month
            monthly_data = {}
            for tx in completed_transactions:
                month_key = f"{tx['date'].year}-{tx['date'].month:02d}"
                if month_key not in monthly_data:
                    monthly_data[month_key] = {
                        'earnings': 0,
                        'count': 0
                    }
                monthly_data[month_key]['earnings'] += tx['amount']
                monthly_data[month_key]['count'] += 1
            
            # Convert to list format
            monthly_earnings = []
            month_names = [
                'January', 'February', 'March', 'April', 'May', 'June',
                'July', 'August', 'September', 'October', 'November', 'December'
            ]
            
            for month_key, data in monthly_data.items():
                year, month = month_key.split('-')
                month_name = f"{month_names[int(month)-1]} {year}"
                monthly_earnings.append({
                    'month': month_key,
                    'month_name': month_name,
                    'earnings': data['earnings'],
                    'transaction_count': data['count']
                })
            
            # Sort by month (newest first)
            monthly_earnings.sort(key=lambda x: x['month'], reverse=True)
            
            # Limit to last 6 months
            monthly_earnings = monthly_earnings[:6]
            
            return Response({
                'status': 'success',
                'monthly_earnings': monthly_earnings
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch monthly earnings',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class MerchantComplaintsAPIView(APIView):
    """
    API endpoint to get merchant's complaints (using separate table)
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Get complaints from MerchantComplaintTable for this merchant
            complaints = MerchantComplaintTable.objects.filter(MERCHANTID=merchant).order_by('-id')
            
            complaints_data = []
            for complaint in complaints:
                complaints_data.append({
                    'id': complaint.id,
                    'complaint': complaint.complaint,
                    'reply': complaint.reply,
                    'created_at': complaint.id,
                    'status': 'Resolved' if complaint.reply and complaint.reply.strip() != '' else 'Pending',
                })
            
            return Response({
                'status': 'success',
                'data': complaints_data,
                'total_complaints': len(complaints_data)
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch complaints',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SubmitComplaintAPIView(APIView):
    """
    API endpoint to submit a new complaint
    """
    
    def post(self, request):
        try:
            login_id = request.data.get('login_id')
            complaint_text = request.data.get('complaint')
            
            if not all([login_id, complaint_text]):
                return Response({
                    'status': 'error',
                    'message': 'Login ID and complaint text are required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get merchant by login ID
            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Create complaint using MerchantComplaintTable
            complaint = MerchantComplaintTable.objects.create(
                MERCHANTID=merchant,
                complaint=complaint_text,
                reply='',  # Empty reply initially
            )
            
            return Response({
                'status': 'success',
                'message': 'Complaint submitted successfully',
                'complaint_id': complaint.id,
                'complaint': complaint.complaint,
                'created_at': complaint.id,
                'status': 'Pending'
            }, status=status.HTTP_201_CREATED)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to submit complaint',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ComplaintStatisticsAPIView(APIView):
    """
    API endpoint to get complaint statistics
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            merchant = MerchantTable.objects.get(LOGINID=login_id)
            
            # Use MerchantComplaintTable for statistics
            complaints = MerchantComplaintTable.objects.filter(MERCHANTID=merchant)
            
            total_complaints = complaints.count()
            resolved_complaints = complaints.exclude(reply='').count()
            pending_complaints = total_complaints - resolved_complaints
            
            return Response({
                'status': 'success',
                'statistics': {
                    'total_complaints': total_complaints,
                    'resolved_complaints': resolved_complaints,
                    'pending_complaints': pending_complaints,
                    'resolution_rate': round((resolved_complaints / total_complaints * 100) if total_complaints > 0 else 0, 2),
                }
            }, status=status.HTTP_200_OK)
            
        except MerchantTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Merchant not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch complaint statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class ActiveProductsAPIView(APIView):
    """
    API endpoint to get all active products available for bidding
    """
    
    def get(self, request):
        try:
            # Get all products that are approved
            products = ProductTable.objects.filter(status='Approved')
            print(f"Found {products.count()} approved products")
            
            products_data = []
            for product in products:
                # Get bidding info for this product
                bids = BiddingTable.objects.filter(PRODUCTID=product)
                highest_bid = bids.order_by('-price').first()
                total_bids = bids.count()
                
                product_data = {
                    'id': product.id,
                    'name': product.name,
                    'image': product.image.url if product.image else None,
                    'productdetails': product.productdetails,
                    'price': product.price,
                    'highest_bid': highest_bid.price if highest_bid and not product.is_sealed else product.price,
                    'total_bids': total_bids,
                    'category': product.category,
                    'is_sealed': product.is_sealed,
                }
                
                # Add merchant info if available
                if product.MERCHANTID:
                    product_data['merchant_name'] = product.MERCHANTID.name
                
                products_data.append(product_data)
            
            return Response({
                'status': 'success',
                'data': products_data,
                'total_products': len(products_data)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in ActiveProductsAPIView: {str(e)}")
            return Response({
                'status': 'error',
                'message': 'Failed to fetch products',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserBiddingHistoryAPIView(APIView):
    """
    API endpoint to get user's bidding history
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            print(f"Received login_id for bidding history: {login_id}")
            
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user by login ID
            try:
                user = UserTable.objects.get(LOGINID=login_id)
                print(f"Found user for bidding history: {user.name}")
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Get user's bidding history
            bids = BiddingTable.objects.filter(USERID=user).order_by('-dateandtime')
            print(f"Found {bids.count()} bids for user")
            
            # Manual serialization to avoid serializer issues
            bids_data = []
            for bid in bids:
                bid_data = {
                    'id': bid.id,
                    'price': bid.price,
                    'status': bid.status,
                    'dateandtime': bid.dateandtime.isoformat() if bid.dateandtime else None,
                }
                
                # Add product info if available
                if bid.PRODUCTID:
                    bid_data['product'] = {
                        'id': bid.PRODUCTID.id,
                        'name': bid.PRODUCTID.name,
                        'image': bid.PRODUCTID.image.url if bid.PRODUCTID.image else None,
                    }
                    # Add merchant info if available
                    if bid.PRODUCTID.MERCHANTID:
                        bid_data['merchant_name'] = bid.PRODUCTID.MERCHANTID.name
                
                bids_data.append(bid_data)
            
            return Response({
                'status': 'success',
                'data': bids_data,
                'total_bids': len(bids_data)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in UserBiddingHistoryAPIView: {str(e)}")
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bidding history',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PlaceBidAPIView(APIView):
    """
    API endpoint for users to place bids
    """
    
    def post(self, request):
        try:
            login_id = request.data.get('login_id')  # Change from USERID to login_id
            product_id = request.data.get('PRODUCTID')
            bid_price = request.data.get('price')
            
            print(f"Received - login_id: {login_id}, product_id: {product_id}, bid_price: {bid_price}")
            
            if not all([login_id, product_id, bid_price]):
                return Response({
                    'status': 'error',
                    'message': 'All fields are required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get user by login_id
            try:
                user = UserTable.objects.get(LOGINID=login_id)
                print(f"Found user: {user.name} (ID: {user.id})")
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Get product
            try:
                product = ProductTable.objects.get(id=product_id)
                print(f"Found product: {product.name} (Price: {product.price})")
            except ProductTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'Product not found'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Check if bid is higher than current highest bid
            highest_bid = BiddingTable.objects.filter(PRODUCTID=product_id).order_by('-price').first()
            current_highest = highest_bid.price if highest_bid else product.price
            
            print(f"Current highest bid: {current_highest}")
            
            if int(bid_price) <= current_highest:
                return Response({
                    'status': 'error',
                    'message': f'Bid must be higher than current highest bid (₹{current_highest})'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create new bid
            bid = BiddingTable.objects.create(
                USERID=user,  # Use the UserTable object
                PRODUCTID=product,
                price=bid_price,
                status='Active',
                dateandtime=timezone.now()
            )
            
            print(f"Created bid with ID: {bid.id}")
            
            # Return simplified response without serializer
            return Response({
                'status': 'success',
                'message': 'Bid placed successfully',
                'bid_id': bid.id,
                'product_name': product.name,
                'bid_amount': bid.price,
                'status': bid.status
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            print(f"Error in PlaceBidAPIView: {str(e)}")
            return Response({
                'status': 'error',
                'message': 'Failed to place bid',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserBiddingStatisticsAPIView(APIView):
    """
    API endpoint to get user's bidding statistics
    """
    
    def get(self, request):
        try:
            user_id = request.GET.get('user_id')
            if not user_id:
                return Response({
                    'status': 'error',
                    'message': 'User ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user's bidding statistics
            total_bids = BiddingTable.objects.filter(USERID=user_id).count()
            active_bids = BiddingTable.objects.filter(USERID=user_id, status='Active').count()
            won_bids = BiddingTable.objects.filter(USERID=user_id, status='Accepted').count()
            total_spent = BiddingTable.objects.filter(USERID=user_id).aggregate(Sum('price'))['price__sum'] or 0
            
            # Get recent activity
            recent_bids = BiddingTable.objects.filter(USERID=user_id).order_by('-dateandtime')[:5]
            recent_activity = BiddingHistorySerializer(recent_bids, many=True).data
            
            return Response({
                'status': 'success',
                'statistics': {
                    'total_bids': total_bids,
                    'active_bids': active_bids,
                    'won_bids': won_bids,
                    'total_spent': total_spent,
                    'success_rate': (won_bids / total_bids * 100) if total_bids > 0 else 0,
                },
                'recent_activity': recent_activity
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# --- Staff Module APIs ---

class AddStaffAPI(APIView):
    def post(self, request):
        try:
            name = request.data.get('name')
            email = request.data.get('email_id')
            phone = request.data.get('phoneno')
            address = request.data.get('address')
            username = request.data.get('username')
            password = request.data.get('password')
            image = request.FILES.get('image')

            if LoginTable.objects.filter(username=username).exists():
                return Response({'status': 'error', 'message': 'Username already exists'}, status=400)

            with transaction.atomic():
                login = LoginTable.objects.create(username=username, password=password, usertype='staff')
                staff = StaffTable.objects.create(
                    name=name, email_id=email, phoneno=phone, address=address, LOGINID=login, image=image
                )
            
            return Response({'status': 'success', 'message': 'Staff added successfully'}, status=201)
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=500)

class ListStaffAPI(APIView):
    def get(self, request):
        staff = StaffTable.objects.all()
        serializer = StaffTableSerializer(staff, many=True)
        return Response({'status': 'success', 'data': serializer.data})

class AssignProductToStaffAPI(APIView):
    def post(self, request):
        product_id = request.data.get('product_id')
        staff_id = request.data.get('staff_id')
        try:
            product = ProductTable.objects.get(id=product_id)
            staff = StaffTable.objects.get(id=staff_id)
            product.assigned_staff = staff
            product.status = 'Assigned'
            product.save()
            return Response({'status': 'success', 'message': 'Product assigned to staff'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

class StaffAssignedProductsAPI(APIView):
    def get(self, request):
        login_id = request.GET.get('login_id')
        try:
            staff = StaffTable.objects.get(LOGINID=login_id)
            products = ProductTable.objects.filter(assigned_staff=staff)
            serializer = ProductTableSerializer(products, many=True)
            return Response({'status': 'success', 'data': serializer.data})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

class StaffVerifyProductAPI(APIView):
    def post(self, request):
        product_id = request.data.get('product_id')
        try:
            product = ProductTable.objects.get(id=product_id)
            product.status = 'Verified'
            product.save()
            return Response({'status': 'success', 'message': 'Product marked as verified'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

class ApproveProductAPI(APIView):
    def post(self, request):
        product_id = request.data.get('product_id')
        try:
            product = ProductTable.objects.get(id=product_id)
            product.status = 'Approved'
            product.save()
            return Response({'status': 'success', 'message': 'Product approved successfully'})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=400)

class PendingProductsAPI(APIView):
    def get(self, request):
        try:
            products = ProductTable.objects.filter(status='Pending')
            serializer = ProductTableSerializer(products, many=True)
            return Response({'status': 'success', 'data': serializer.data})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=500)

class VerifiedProductsAPI(APIView):
    def get(self, request):
        try:
            products = ProductTable.objects.filter(status='Verified')
            serializer = ProductTableSerializer(products, many=True)
            return Response({'status': 'success', 'data': serializer.data})
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=500)
class UserTransactionsAPIView(APIView):
    """
    API endpoint to get user's transactions
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user by login ID
            try:
                user = UserTable.objects.get(LOGINID=login_id)
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Get transactions where user is the bidder
            user_biddings = BiddingTable.objects.filter(USERID=user)
            transactions = TransactionTable.objects.filter(BIDDINGID__in=user_biddings).order_by('-dateandtime')
            
            transactions_data = []
            for transaction in transactions:
                bidding = transaction.BIDDINGID
                if bidding and bidding.PRODUCTID:
                    transactions_data.append({
                        'id': transaction.id,
                        'transaction_id': transaction.TransactionID,
                        'product_name': bidding.PRODUCTID.name,
                        'product_image': bidding.PRODUCTID.image.url if bidding.PRODUCTID.image else None,
                        'merchant_name': bidding.PRODUCTID.MERCHANTID.name if bidding.PRODUCTID.MERCHANTID else 'Unknown Merchant',
                        'bid_amount': bidding.price,
                        'transaction_date': transaction.dateandtime.isoformat() if transaction.dateandtime else None,
                        'status': 'Completed',  # Since it's a transaction, it's completed
                    })
            
            return Response({
                'status': 'success',
                'data': transactions_data,
                'total_transactions': len(transactions_data)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch user transactions',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserTransactionStatisticsAPIView(APIView):
    """
    API endpoint to get user's transaction statistics
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user by login ID
            try:
                user = UserTable.objects.get(LOGINID=login_id)
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Get user's bids and transactions
            user_biddings = BiddingTable.objects.filter(USERID=user)
            user_transactions = TransactionTable.objects.filter(BIDDINGID__in=user_biddings)
            
            # Calculate total spent by iterating through transactions
            total_spent = 0
            for transaction in user_transactions:
                if transaction.BIDDINGID and transaction.BIDDINGID.price:
                    total_spent += transaction.BIDDINGID.price
            
            # Alternative method using list comprehension (more efficient)
            # total_spent = sum(transaction.BIDDINGID.price for transaction in user_transactions 
            #                  if transaction.BIDDINGID and transaction.BIDDINGID.price)
            
            # Calculate statistics
            total_transactions = user_transactions.count()
            successful_bids = user_biddings.filter(status='Accepted').count()
            active_bids = user_biddings.filter(status='Active').count()
            
            statistics = {
                'total_transactions': total_transactions,
                'total_spent': total_spent,
                'successful_bids': successful_bids,
                'active_bids': active_bids,
                'total_bids': user_biddings.count(),
            }
            
            return Response({
                'status': 'success',
                'statistics': statistics
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f"Error in UserTransactionStatisticsAPIView: {str(e)}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            return Response({
                'status': 'error',
                'message': 'Failed to fetch statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserComplaintsAPIView(APIView):
    """
    API endpoint to get user's complaints
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user by login ID
            try:
                user = UserTable.objects.get(LOGINID=login_id)
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Get user's complaints ordered by latest first
            complaints = ComplaintTable.objects.filter(USERID=user).order_by('-id')
            
            complaints_data = []
            for complaint in complaints:
                complaints_data.append({
                    'id': complaint.id,
                    'complaint': complaint.complaint,
                    'reply': complaint.reply,
                    'created_at': complaint.id,  # Using ID as timestamp proxy
                    'status': self._get_complaint_status(complaint.reply),
                })
            
            return Response({
                'status': 'success',
                'data': complaints_data,
                'total_complaints': len(complaints_data)
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch complaints',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _get_complaint_status(self, reply):
        """Determine complaint status based on reply"""
        if not reply or reply.strip() == '':
            return 'Pending'
        else:
            return 'Resolved'

class SubmitUserComplaintAPIView(APIView):
    """
    API endpoint for users to submit complaints
    """
    
    def post(self, request):
        try:
            login_id = request.data.get('login_id')
            complaint_text = request.data.get('complaint')
            
            if not all([login_id, complaint_text]):
                return Response({
                    'status': 'error',
                    'message': 'Login ID and complaint text are required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user by login ID
            try:
                user = UserTable.objects.get(LOGINID=login_id)
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Create complaint
            complaint = ComplaintTable.objects.create(
                USERID=user,
                complaint=complaint_text,
                reply='',  # Empty reply initially
            )
            
            return Response({
                'status': 'success',
                'message': 'Complaint submitted successfully',
                'complaint_id': complaint.id,
                'complaint': complaint.complaint,
                'created_at': complaint.id,
                'status': 'Pending'
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to submit complaint',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserComplaintStatisticsAPIView(APIView):
    """
    API endpoint to get user's complaint statistics
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Get user by login ID
            try:
                user = UserTable.objects.get(LOGINID=login_id)
            except UserTable.DoesNotExist:
                return Response({
                    'status': 'error',
                    'message': 'User not found'
                }, status=status.HTTP_404_NOT_FOUND)

            # Get user's complaints
            complaints = ComplaintTable.objects.filter(USERID=user)
            
            total_complaints = complaints.count()
            resolved_complaints = complaints.exclude(reply='').count()
            pending_complaints = total_complaints - resolved_complaints
            
            resolution_rate = round((resolved_complaints / total_complaints * 100) if total_complaints > 0 else 0, 2)
            
            return Response({
                'status': 'success',
                'statistics': {
                    'total_complaints': total_complaints,
                    'resolved_complaints': resolved_complaints,
                    'pending_complaints': pending_complaints,
                    'resolution_rate': resolution_rate,
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch complaint statistics',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ExtendBiddingAPIView(APIView):
    """
    API endpoint for merchants to extend bidding end date
    """
    
    def post(self, request, product_id):
        try:
            extension_days = request.data.get('extension_days', 7)
            
            try:
                extension_days = int(extension_days)
            except (ValueError, TypeError):
                return Response({
                    'status': 'error',
                    'message': 'Valid extension days (integer) are required'
                }, status=status.HTTP_400_BAD_REQUEST)

            if extension_days == 0:
                return Response({
                    'status': 'error',
                    'message': 'Extension days cannot be zero'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            product = ProductTable.objects.get(id=product_id)
            
            # Check if product belongs to the requesting merchant
            login_id = request.data.get('login_id')
            if login_id:
                merchant = MerchantTable.objects.get(LOGINID=login_id)
                if product.MERCHANTID != merchant:
                    return Response({
                        'status': 'error',
                        'message': 'You can only modify bidding for your own products'
                    }, status=status.HTTP_403_FORBIDDEN)
            
            # Modify the bidding end date
            current_end_date = product.bidding_end_date or timezone.now()
            new_end_date = current_end_date + timedelta(days=extension_days)
            
            # Prevent setting a date too far in the past if it's currently active?
            # Or just allow it to end immediately if it goes into the past.
            
            product.bidding_end_date = new_end_date
            product.extended_count += 1
            product.save()
            
            action = "extended" if extension_days > 0 else "shortened"
            
            return Response({
                'status': 'success',
                'message': f'Bidding {action} by {abs(extension_days)} days',
                'new_end_date': product.bidding_end_date,
                'extended_count': product.extended_count
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to extend bidding',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SelectWinnerAPIView(APIView):
    """
    API endpoint for merchants to select winning bid
    """
    
    def post(self, request, product_id):
        try:
            bid_id = request.data.get('bid_id')
            login_id = request.data.get('login_id')
            
            if not bid_id:
                return Response({
                    'status': 'error',
                    'message': 'Bid ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            product = ProductTable.objects.get(id=product_id)
            
            # Verify merchant ownership
            if login_id:
                merchant = MerchantTable.objects.get(LOGINID=login_id)
                if product.MERCHANTID != merchant:
                    return Response({
                        'status': 'error',
                        'message': 'You can only select winners for your own products'
                    }, status=status.HTTP_403_FORBIDDEN)
            
            # Get the bid to be selected as winner
            winning_bid = BiddingTable.objects.get(id=bid_id, PRODUCTID=product)
            
            # Reset previous winners for this product
            BiddingTable.objects.filter(PRODUCTID=product, is_winner=True).update(is_winner=False)
            
            # Set new winner
            winning_bid.is_winner = True
            winning_bid.status = 'Won'
            winning_bid.save()
            
            # Mark other bids as lost
            BiddingTable.objects.filter(
                PRODUCTID=product
            ).exclude(id=bid_id).update(status='Lost')
            
            # Deactivate product
            product.is_active = False
            product.save()
            
            serializer = BiddingTableDetailSerializer(winning_bid)
            
            return Response({
                'status': 'success',
                'message': 'Winner selected successfully',
                'winner': serializer.data
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except BiddingTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Bid not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to select winner',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class AutoSelectWinnerAPIView(APIView):
    """
    API endpoint to automatically select highest bidder as winner when bidding ends
    """
    
    def post(self, request, product_id):
        try:
            product = ProductTable.objects.get(id=product_id)
            
            # Check if bidding has ended
            if product.bidding_end_date and product.bidding_end_date > timezone.now():
                return Response({
                    'status': 'error',
                    'message': 'Bidding has not ended yet'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get highest bid
            highest_bid = BiddingTable.objects.filter(
                PRODUCTID=product
            ).order_by('-price').first()
            
            if not highest_bid:
                return Response({
                    'status': 'error',
                    'message': 'No bids found for this product'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Select highest bid as winner
            BiddingTable.objects.filter(PRODUCTID=product, is_winner=True).update(is_winner=False)
            
            highest_bid.is_winner = True
            highest_bid.status = 'Won'
            highest_bid.save()
            
            # Mark other bids as lost
            BiddingTable.objects.filter(
                PRODUCTID=product
            ).exclude(id=highest_bid.id).update(status='Lost')
            
            # Deactivate product
            product.is_active = False
            product.save()
            
            serializer = BiddingTableDetailSerializer(highest_bid)
            
            return Response({
                'status': 'success',
                'message': 'Winner selected automatically',
                'winner': serializer.data
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to select winner',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserWonProductsAPIView(APIView):
    """
    API endpoint for users to see products they've won
    """
    
    def get(self, request):
        try:
            login_id = request.GET.get('login_id')
            if not login_id:
                return Response({
                    'status': 'error',
                    'message': 'Login ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            user = UserTable.objects.get(LOGINID=login_id)
            
            # Get won bids
            won_bids = BiddingTable.objects.filter(
                USERID=user, 
                is_winner=True
            ).order_by('-dateandtime')
            
            won_products = []
            for bid in won_bids:
                product = bid.PRODUCTID
                # Check if payment already made
                transaction_exists = TransactionTable.objects.filter(BIDDINGID=bid).exists()
                
                won_products.append({
                    'bid_id': bid.id,
                    'product_id': product.id,
                    'product_name': product.name,
                    'product_image': product.image.url if product.image else None,
                    'product_details': product.productdetails,
                    'winning_bid': bid.price,
                    'merchant_name': product.MERCHANTID.name,
                    'merchant_email': product.MERCHANTID.email_id,
                    'merchant_phone': product.MERCHANTID.phoneno,
                    'bid_date': bid.dateandtime,
                    'payment_made': transaction_exists,
                    'payment_status': 'Paid' if transaction_exists else 'Pending'
                })
            
            return Response({
                'status': 'success',
                'data': won_products,
                'total_won': len(won_products)
            }, status=status.HTTP_200_OK)
            
        except UserTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch won products',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class MakePaymentAPIView(APIView):
    """
    API endpoint for users to make payment for won products
    """
    
    def post(self, request, bid_id):
        try:
            transaction_id = request.data.get('transaction_id')
            payment_method = request.data.get('payment_method', 'Online')
            
            if not transaction_id:
                return Response({
                    'status': 'error',
                    'message': 'Transaction ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            bid = BiddingTable.objects.get(id=bid_id, is_winner=True)
            
            # Check if payment already exists
            if TransactionTable.objects.filter(BIDDINGID=bid).exists():
                return Response({
                    'status': 'error',
                    'message': 'Payment already made for this bid'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create transaction
            transaction = TransactionTable.objects.create(
                BIDDINGID=bid,
                TransactionID=transaction_id,
                amount=bid.price,
                payment_status='Completed',
                dateandtime=timezone.now()
            )
            
            return Response({
                'status': 'success',
                'message': 'Payment completed successfully',
                'transaction_id': transaction.TransactionID,
                'amount': transaction.amount,
                'payment_date': transaction.dateandtime
            }, status=status.HTTP_201_CREATED)
            
        except BiddingTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Winning bid not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to process payment',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ProductBiddingStatusAPIView(APIView):
    """
    API endpoint to check product bidding status and time remaining
    """
    
    def get(self, request, product_id):
        try:
            product = ProductTable.objects.get(id=product_id)
            
            # Calculate time remaining
            time_remaining = None
            bidding_status = 'Not Started'
            
            if product.bidding_end_date:
                now = timezone.now()
                if now < product.bidding_end_date:
                    time_remaining = product.bidding_end_date - now
                    bidding_status = 'Active'
                else:
                    bidding_status = 'Ended'
            
            # Get highest bid
            highest_bid = BiddingTable.objects.filter(
                PRODUCTID=product
            ).order_by('-price').first()
            
            # Check if winner selected
            winner = BiddingTable.objects.filter(PRODUCTID=product, is_winner=True).first()
            
            return Response({
                'status': 'success',
                'product_id': product.id,
                'product_name': product.name,
                'bidding_end_date': product.bidding_end_date,
                'time_remaining': str(time_remaining) if time_remaining else None,
                'bidding_status': bidding_status,
                'is_active': product.is_active,
                'highest_bid': highest_bid.price if highest_bid else product.price,
                'winner_selected': winner is not None,
                'winner_name': winner.USERID.name if winner else None
            }, status=status.HTTP_200_OK)
            
        except ProductTable.DoesNotExist:
            return Response({
                'status': 'error',
                'message': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to fetch bidding status',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PredictPriceAPIView(APIView):
    """
    API endpoint to predict the price of a product based on similar products
    """
    def post(self, request):
        try:
            name = request.data.get('name')
            category = request.data.get('category')
            description = request.data.get('description', '')
            
            if not name or not category:
                return Response({
                    'status': 'error',
                    'message': 'Product name and category are required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # 1. Fetch similar products
            # Try exact category match first
            similar_products = ProductTable.objects.filter(category=category).exclude(name=name)[:15]
            
            if not similar_products.exists():
                # Try partial match on name or category
                similar_products = ProductTable.objects.filter(
                    Q(category__icontains=category) | 
                    Q(name__icontains=name)
                ).exclude(name=name)[:15]

            # 2. Prepare data for the AI
            competitor_data = []
            for prod in similar_products:
                winning_bid = BiddingTable.objects.filter(PRODUCTID=prod, is_winner=True).first()
                # Ensure price is not None for the AI prompt
                price = (winning_bid.price if winning_bid and winning_bid.price else prod.price) or 0
                competitor_data.append(f"Product: {prod.name}, Price: {price}, Category: {prod.category}")

            # 3. Call OpenRouter API
            import requests
            import json
            import re

            OPENROUTER_API_KEY = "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" 

            prompt = f"""
            SYSTEM: You are a professional valuation expert for a high-end online auction platform in India.
            USER: Predict the price and future value for product: "{name}" in category: "{category}".
            Product Description: {description}
            
            ### Context from our database:
            {chr(10).join(competitor_data) if competitor_data else "No directly similar products found."}
            
            ### Task:
            Suggest the following in Indian Rupees (INR):
            1. Actual Market Price: What the product currently costs in the market.
            2. Suggested Starting Price: The recommended initial price for the bidding platform.
            3. Predicted Highest Bid: The maximum amount you predict users will bid.
            4. Suggested Bid Deadline: How many days should the bidding window remain open (e.g., 3, 7, 14, or 30 days) based on the product type, category, and demand.
            Also estimate future earning potential.

            ### Response Format (STRICT JSON ONLY):
            {{
              "actual_market_price": integer_value,
              "suggested_starting_price": integer_value,
              "predicted_highest_bid": integer_value,
              "suggested_deadline_days": integer_value,
              "explanation": "2-3 detailed sentences",
              "potential_earnings": "1-2 sentences about future value",
              "confidence_score": float_between_0_and_1
            }}

            CRITICAL: RETURN ONLY THE JSON OBJECT. NO CONVERSATION. NO MARKDOWN. NO INTRO. NO OUTRO. START WITH '{{' AND END WITH '}}'.
            """

            response = requests.post(
                url="https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                data=json.dumps({
                    "model": "openrouter/free",
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.1,
                    "max_tokens": 1000
                })
            )

            if response.status_code == 200:
                result = response.json()
                # content = result['choices'][0]['message']['content'].strip()
                content = result.get('choices', [{}])[0].get('message', {}).get('content')
                
                if content is None:
                    print(f"--- EMPTY AI RESPONSE ---\n{result}\n-----------------------")
                    content = ""
                else:
                    content = content.strip()
                    print(f"--- RAW AI RESPONSE ---\n{content}\n-----------------------")
                
                # Robust JSON extraction using regex to find the first '{' and last '}'
                try:
                    match = re.search(r'(\{.*\})', content, re.DOTALL)
                    if match:
                        json_str = match.group(1)
                    else:
                        json_str = content

                    prediction = json.loads(json_str)
                    
                    # Ensure all expected keys exist
                    prediction.setdefault('actual_market_price', 0)
                    prediction.setdefault('suggested_starting_price', prediction.get('suggested_price_inr', 0))
                    prediction.setdefault('predicted_highest_bid', 0)
                    prediction.setdefault('suggested_deadline_days', 7)
                    prediction.setdefault('explanation', 'No explanation provided.')
                    prediction.setdefault('potential_earnings', 'No data on potential earnings.')
                    prediction.setdefault('confidence_score', 0.5)
                    
                    return Response({
                        'status': 'success',
                        'data': prediction
                    }, status=status.HTTP_200_OK)
                    
                except json.JSONDecodeError:
                    # Final fallback: Extract data from plain text
                    # 1. Look for any number that follows an Indian currency sign or abbreviation
                    price_match = re.search(r'(?:Rs\.?|INR|₹)\s?([\d,]+)', content, re.IGNORECASE)
                    if not price_match:
                        # Try to find any number >= 100 that isn't a likely year
                        price_match = re.search(r'\b(?<!-)(?<!/)(?<!\d)(?:[1-9]\d{2,})\b', content)
                    
                    if price_match:
                        price_str = price_match.group(1).replace(',', '') if price_match.groups() else price_match.group(0)
                        try:
                            suggested_price = int(float(price_str))
                            if suggested_price in [2024, 2025, 2026]: # Ignore years
                                suggested_price = 0
                        except:
                            suggested_price = 0
                    else:
                        suggested_price = 0

                    market_price = int(suggested_price * 1.2) # Simple fallback logic
                    highest_bid = int(suggested_price * 1.5)
                    
                    # 2. Extract confidence
                    conf_match = re.search(r'(?:confidence|score).*?(\d(?:\.\d)?)', content, re.IGNORECASE)
                    confidence = float(conf_match.group(1)) if conf_match else 0.5
                    
                    # 3. Clean up the response text for explanation
                    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', content) if s.strip()]
                    explanation = " ".join(sentences[:3]) if sentences else "Valuation based on current Indian market trends."
                    earnings = " ".join(sentences[3:]) if len(sentences) > 3 else "High potential for resale or long-term investment utility."

                    # Fallback: deadline based on category heuristic
                    category_lower = category.lower() if category else ''
                    if any(k in category_lower for k in ['antique', 'art', 'jewel', 'luxury']):
                        fallback_deadline = 14
                    elif any(k in category_lower for k in ['electronic', 'vehicle', 'property']):
                        fallback_deadline = 7
                    else:
                        fallback_deadline = 7

                    return Response({
                        'status': 'success',
                        'data': {
                            'actual_market_price': market_price,
                            'suggested_starting_price': suggested_price,
                            'predicted_highest_bid': highest_bid,
                            'suggested_deadline_days': fallback_deadline,
                            'explanation': explanation,
                            'potential_earnings': earnings,
                            'confidence_score': confidence
                        }
                    }, status=status.HTTP_200_OK)
            else:
                print(f"OpenRouter Error: {response.status_code} - {response.text}")
                return Response({
                    'status': 'error',
                    'message': 'Failed to get prediction from AI service',
                    'status_code': response.status_code
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except Exception as e:
            import traceback
            error_msg = traceback.format_exc()
            print(f"Error in PredictPriceAPIView: {error_msg}")
            return Response({
                'status': 'error',
                'message': 'Failed to predict price',
                'error': str(e),
                'traceback': error_msg
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
