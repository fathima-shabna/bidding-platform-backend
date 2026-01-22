from datetime import timedelta, timezone
from rest_framework import serializers
from BiddingPlatformApp.models import *
from django.utils import timezone

   


class LoginTableSerializer(serializers.ModelSerializer):
    """Serializer for LoginTable model"""
    
    class Meta:
        model = LoginTable
        fields = ['id', 'username', 'password', 'usertype']
    #     extra_kwargs = {
    #         'password': {'write_only': True}  # Don't expose password in responses
    #     }
    
    # def create(self, validated_data):
    #     """Override create to hash password if needed"""
    #     # You can add password hashing here
    #     # from django.contrib.auth.hashers import make_password
    #     # validated_data['password'] = make_password(validated_data['password'])
    #     return super().create(validated_data)


class UserTableSerializer(serializers.ModelSerializer):
    """Serializer for UserTable model"""
    login_username = serializers.CharField(source='LOGINID.username', read_only=True)
    login_usertype = serializers.CharField(source='LOGINID.usertype', read_only=True)
    
    class Meta:
        model = UserTable
        fields = [
            'id',
            'name',
            'email_id',
            'phoneno',
            'address',
            'acdetails',
            'LOGINID',
            'image',
            'login_username',
            'login_usertype'
        ]
    
    def validate_email_id(self, value):
        """Validate email format"""
        if value and '@' not in value:
            raise serializers.ValidationError("Invalid email format")
        return value
    
    def validate_phoneno(self, value):
        """Validate phone number"""
        if value and (value < 1000000000 or value > 9999999999):
            raise serializers.ValidationError("Phone number must be 10 digits")
        return value


class UserTableCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating user with login credentials"""
    username = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    
    class Meta:
        model = UserTable
        fields = [
            'id',
            'name',
            'email_id',
            'phoneno',
            'address',
            'acdetails',
            'image',
            'username',
            'password'
        ]
    
    def create(self, validated_data):
        """Create user with associated login"""
        username = validated_data.pop('username')
        password = validated_data.pop('password')
        
        # Create login entry
        login = LoginTable.objects.create(
            username=username,
            password=password,
            usertype='user'
        )
        
        # Create user with login reference
        user = UserTable.objects.create(LOGINID=login, **validated_data)
        return user


class MerchantTableSerializer(serializers.ModelSerializer):
    """Serializer for MerchantTable model"""
    login_username = serializers.CharField(source='LOGINID.username', read_only=True)
    login_usertype = serializers.CharField(source='LOGINID.usertype', read_only=True)
    
    class Meta:
        model = MerchantTable
        fields = [
            'id',
            'name',
            'email_id',
            'phoneno',
            'address',
            'acdetails',
            'LOGINID',
            'image',
            'login_username',
            'login_usertype'
        ]
    
    def validate_email_id(self, value):
        """Validate email format"""
        if value and '@' not in value:
            raise serializers.ValidationError("Invalid email format")
        return value
    
    def validate_phoneno(self, value):
        """Validate phone number"""
        if value and (value < 1000000000 or value > 9999999999):
            raise serializers.ValidationError("Phone number must be 10 digits")
        return value


class MerchantTableCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating merchant with login credentials"""
    username = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    business_name = serializers.CharField(write_only=True)  # Add this field

    class Meta:
        model = MerchantTable
        fields = [
            'id',
            'name',
            'business_name',
            'email_id',
            'phoneno',
            'address',
            'acdetails',
            'image',
            'username',
            'password'
        ]

    def create(self, validated_data):
        """Create merchant with associated login"""
        username = validated_data.pop('username')
        password = validated_data.pop('password')
        business_name = validated_data.pop('business_name', None)
        
        # Create login entry
        login = LoginTable.objects.create(
            username=username,
            password=password,
            usertype='pending'
        )
        
        # Create merchant with login reference
        merchant = MerchantTable.objects.create(LOGINID=login, **validated_data)
        return merchant

class StaffTableSerializer(serializers.ModelSerializer):
    """Serializer for StaffTable model"""
    login_username = serializers.CharField(source='LOGINID.username', read_only=True)
    
    class Meta:
        model = StaffTable
        fields = [
            'id', 'name', 'email_id', 'phoneno', 'address', 'LOGINID', 'image', 'login_username'
        ]

# class ProductTableSerializer(serializers.ModelSerializer):
#     merchant_name = serializers.CharField(source='MERCHANTID.name', read_only=True)
#     merchant_email = serializers.CharField(source='MERCHANTID.email_id', read_only=True)
#     time_remaining = serializers.SerializerMethodField()
#     bidding_status = serializers.SerializerMethodField()
    
#     class Meta:
#         model = ProductTable
#         fields = [
#             'id', 'name', 'image', 'price', 'MERCHANTID', 'productdetails',
#             'bidding_end_date', 'is_active', 'extended_count',
#             'merchant_name', 'merchant_email', 'time_remaining', 'bidding_status'
#         ]
    
#     def get_time_remaining(self, obj):
#         if obj.bidding_end_date:
#             now = timezone.now()
#             if now < obj.bidding_end_date:
#                 return obj.bidding_end_date - now
#         return None
    
#     def get_bidding_status(self, obj):
#         if not obj.bidding_end_date:
#             return 'Not Started'
        
#         now = timezone.now()
#         if now > obj.bidding_end_date:
#             return 'Ended'
#         elif now >= obj.bidding_end_date - timedelta(hours=24):
#             return 'Ending Soon'
#         else:
#             return 'Active'

class ProductTableCreateSerializer(serializers.ModelSerializer):
    bidding_duration_days = serializers.IntegerField(write_only=True, required=False, default=7)
    is_sealed = serializers.BooleanField(required=False, default=False)
    status = serializers.CharField(required=False)
    MERCHANTID = serializers.PrimaryKeyRelatedField(queryset=MerchantTable.objects.all())
    
    class Meta:
        model = ProductTable
        fields = [
            'id', 'name', 'category', 'image', 'price', 'MERCHANTID', 
            'productdetails', 'bidding_duration_days', 'is_sealed', 'status'
        ]
    
    def validate(self, attrs):
        print("=== VALIDATE METHOD ===")
        print("Attributes received:", attrs)
        return attrs
    
    def create(self, validated_data):
        print("=== CREATE METHOD ===")
        print("Validated data:", validated_data)
        
        try:
            # Extract bidding_duration_days
            bidding_duration_days = validated_data.pop('bidding_duration_days', 7)
            print(f"Bidding duration: {bidding_duration_days} days")
            
            # Calculate bidding end date - timezone.now() will work correctly now
            validated_data['bidding_end_date'] = timezone.now() + timedelta(days=bidding_duration_days)
            validated_data['is_active'] = True
            validated_data['status'] = 'Pending'
            
            print("Final data for creation:", validated_data)
            
            # Handle image
            image = validated_data.pop('image', None)
            product = ProductTable.objects.create(**validated_data)
            
            if image:
                product.image = image
                product.save()
            
            print("Product created successfully with ID:", product.id)
            return product
            
        except Exception as e:
            print("Error in create method:", str(e))
            raise e
class ProductTableSerializer(serializers.ModelSerializer):
    merchant_name = serializers.CharField(source='MERCHANTID.name', read_only=True)
    merchant_email = serializers.CharField(source='MERCHANTID.email_id', read_only=True)
    time_remaining = serializers.SerializerMethodField()
    bidding_status = serializers.SerializerMethodField()
    highest_bid = serializers.SerializerMethodField()
    total_bids = serializers.SerializerMethodField()
    winner_selected = serializers.SerializerMethodField()
    assigned_staff_name = serializers.CharField(source='assigned_staff.name', read_only=True)
    
    class Meta:
        model = ProductTable
        fields = [
            'id', 'name', 'category', 'image', 'price', 'MERCHANTID', 'productdetails',
            'bidding_end_date', 'is_active', 'extended_count', 'is_sealed',
            'merchant_name', 'merchant_email', 'time_remaining', 
            'bidding_status', 'highest_bid', 'total_bids', 'winner_selected',
            'status', 'assigned_staff', 'assigned_staff_name'
        ]
    
    def get_winner_selected(self, obj):
        # Check if any bid is marked as winner for this product
        return BiddingTable.objects.filter(PRODUCTID=obj, is_winner=True).exists()
    
    def get_time_remaining(self, obj):
        try:
            if obj.bidding_end_date:
                now = timezone.now()
                if now < obj.bidding_end_date:
                    remaining = obj.bidding_end_date - now
                    return str(remaining)
            return None
        except Exception as e:
            print(f"Error in get_time_remaining: {e}")
            return None
    
    def get_bidding_status(self, obj):
        try:
            if not obj.bidding_end_date:
                return 'Not Started'
            
            now = timezone.now()
            if now > obj.bidding_end_date:
                return 'Ended'
            elif now >= obj.bidding_end_date - timedelta(hours=24):
                return 'Ending Soon'
            else:
                return 'Active'
        except Exception as e:
            print(f"Error in get_bidding_status: {e}")
            return 'Unknown'
    
    def get_highest_bid(self, obj):
        try:
            from .models import BiddingTable
            highest_bid = BiddingTable.objects.filter(PRODUCTID=obj).order_by('-price').first()
            return highest_bid.price if highest_bid else obj.price
        except Exception as e:
            print(f"Error in get_highest_bid: {e}")
            return obj.price
    
    def get_total_bids(self, obj):
        try:
            from .models import BiddingTable
            return BiddingTable.objects.filter(PRODUCTID=obj).count()
        except Exception as e:
            print(f"Error in get_total_bids: {e}")
            return 0

class ProductTableDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for ProductTable with nested merchant info"""
    merchant = MerchantTableSerializer(source='MERCHANTID', read_only=True)
    
    class Meta:
        model = ProductTable
        fields = [
            'id',
            'name',
            'category',
            'image',
            'price',
            'MERCHANTID',
            # 'numofquantities',
            'productdetails',
            'merchant'
        ]

# class ProductTableCreateSerializer(serializers.ModelSerializer):
#     bidding_duration_days = serializers.IntegerField(write_only=True, required=False, default=7)
    
#     class Meta:
#         model = ProductTable
#         fields = [
#             'id', 'name', 'image', 'price', 'MERCHANTID', 'productdetails',
#             'bidding_duration_days'
#         ]
    
#     def create(self, validated_data):
#         bidding_duration_days = validated_data.pop('bidding_duration_days', 7)
#         validated_data['bidding_end_date'] = timezone.now() + timedelta(days=bidding_duration_days)
#         return super().create(validated_data)

class ComplaintTableSerializer(serializers.ModelSerializer):
    """Serializer for ComplaintTable model"""
    user_name = serializers.CharField(source='USERID.name', read_only=True)
    user_email = serializers.CharField(source='USERID.email_id', read_only=True)
    
    class Meta:
        model = ComplaintTable
        fields = [
            'id',
            'USERID',
            'complaint',
            'reply',
            'user_name',
            'user_email'
        ]
        read_only_fields = ['reply']  # Only admin can add reply


class ComplaintTableDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for ComplaintTable with nested user info"""
    user = UserTableSerializer(source='USERID', read_only=True)
    
    class Meta:
        model = ComplaintTable
        fields = [
            'id',
            'USERID',
            'complaint',
            'reply',
            'user'
        ]


class BiddingTableSerializer(serializers.ModelSerializer):
    """Serializer for BiddingTable model"""
    user_name = serializers.CharField(source='USERID.name', read_only=True)
    product_name = serializers.CharField(source='PRODUCTID.name', read_only=True)
    product_image = serializers.FileField(source='PRODUCTID.image', read_only=True)
    
    class Meta:
        model = BiddingTable
        fields = [
            'id',
            'USERID',
            'PRODUCTID',
            'price',
            'status',
            'dateandtime',
            'user_name',
            'product_name',
            'product_image'
        ]
    
    def validate_price(self, value):
        """Validate bidding price is positive"""
        if value and value < 0:
            raise serializers.ValidationError("Bid price must be positive")
        return value
    
    def validate(self, data):
        """Validate bid price against product base price"""
        if 'PRODUCTID' in data and 'price' in data:
            product = data['PRODUCTID']
            if product.price and data['price'] < product.price:
                raise serializers.ValidationError(
                    f"Bid price must be at least {product.price}"
                )
        return data


class BiddingTableDetailSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='USERID.name', read_only=True)
    user_email = serializers.CharField(source='USERID.email_id', read_only=True)
    user_phone = serializers.CharField(source='USERID.phoneno', read_only=True)
    product_name = serializers.CharField(source='PRODUCTID.name', read_only=True)
    
    class Meta:
        model = BiddingTable
        fields = [
            'id', 'USERID', 'PRODUCTID', 'price', 'status', 
            'dateandtime', 'is_winner', 'user_name', 'user_email', 
            'user_phone', 'product_name'
        ]


class TransactionTableSerializer(serializers.ModelSerializer):
    """Serializer for TransactionTable model"""
    user_name = serializers.CharField(
        source='BIDDINGID.USERID.name', 
        read_only=True
    )
    product_name = serializers.CharField(
        source='BIDDINGID.PRODUCTID.name', 
        read_only=True
    )
    bid_price = serializers.IntegerField(
        source='BIDDINGID.price', 
        read_only=True
    )
    
    class Meta:
        model = TransactionTable
        fields = [
            'id',
            'BIDDINGID',
            'TransactionID',
            'dateandtime',
            'user_name',
            'product_name',
            'bid_price'
        ]
    
    def validate_TransactionID(self, value):
        """Validate transaction ID is unique"""
        if value:
            if TransactionTable.objects.filter(TransactionID=value).exists():
                raise serializers.ValidationError("Transaction ID already exists")
        return value


class TransactionTableDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for TransactionTable with nested relations"""
    bidding = BiddingTableDetailSerializer(source='BIDDINGID', read_only=True)
    
    class Meta:
        model = TransactionTable
        fields = [
            'id',
            'BIDDINGID',
            'TransactionID',
            'dateandtime',
            'bidding'
        ]


# Additional specialized serializers

class LoginSerializer(serializers.Serializer):
    """Serializer for login endpoint"""
    username = serializers.CharField()
    password = serializers.CharField(style={'input_type': 'password'})
    
    def validate(self, data):
        """Validate login credentials"""
        username = data.get('username')
        password = data.get('password')
        
        try:
            login = LoginTable.objects.get(username=username, password=password)
            data['login_id'] = login.id
            data['usertype'] = login.usertype
        except LoginTable.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials")
        
        return data


class BiddingHistorySerializer(serializers.ModelSerializer):
    """Serializer for user bidding history"""
    product = ProductTableSerializer(source='PRODUCTID', read_only=True)
    merchant_name = serializers.CharField(
        source='PRODUCTID.MERCHANTID.name', 
        read_only=True
    )
    
    class Meta:
        model = BiddingTable
        fields = [
            'id',
            'price',
            'status',
            'dateandtime',
            'product',
            'merchant_name'
        ]


class MerchantProductsSerializer(serializers.ModelSerializer):
    """Serializer for merchant's products with bidding info"""
    total_bids = serializers.SerializerMethodField()
    highest_bid = serializers.SerializerMethodField()
    
    class Meta:
        model = ProductTable
        fields = [
            'id',
            'name',
            'category',
            'image',
            'price',
            'numofquantities',
            'productdetails',
            'total_bids',
            'highest_bid'
        ]
    
    def get_total_bids(self, obj):
        """Get total number of bids for this product"""
        return BiddingTable.objects.filter(PRODUCTID=obj).count()
    
    def get_highest_bid(self, obj):
        """Get highest bid for this product"""
        highest = BiddingTable.objects.filter(PRODUCTID=obj).order_by('-price').first()
        return highest.price if highest else obj.price


class WinnerLogSerializer(serializers.ModelSerializer):
    """Serializer for winners log"""
    user = UserTableSerializer(source='USERID', read_only=True)
    product = ProductTableSerializer(source='PRODUCTID', read_only=True)
    transaction = serializers.SerializerMethodField()
    
    class Meta:
        model = BiddingTable
        fields = [
            'id',
            'price',
            'dateandtime',
            'status',
            'user',
            'product',
            'transaction'
        ]
    
    def get_transaction(self, obj):
        """Get associated transaction if exists"""
        try:
            transaction = TransactionTable.objects.get(BIDDINGID=obj)
            return TransactionTableSerializer(transaction).data
        except TransactionTable.DoesNotExist:
            return None


class BiddingTableDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for BiddingTable with nested relations"""
    user_name = serializers.CharField(source='USERID.name', read_only=True)
    user_email = serializers.CharField(source='USERID.email_id', read_only=True)
    user_phone = serializers.CharField(source='USERID.phoneno', read_only=True)
    product_name = serializers.CharField(source='PRODUCTID.name', read_only=True)
    product_image = serializers.FileField(source='PRODUCTID.image', read_only=True)
    product_details = serializers.CharField(source='PRODUCTID.productdetails', read_only=True)
    merchant_name = serializers.CharField(source='PRODUCTID.MERCHANTID.name', read_only=True)
    
    class Meta:
        model = BiddingTable
        fields = [
            'id',
            'USERID',
            'PRODUCTID',
            'price',
            'status',
            'dateandtime',
            'user_name',
            'user_email',
            'user_phone',
            'product_name',
            'product_image',
            'product_details',
            'merchant_name'
        ]