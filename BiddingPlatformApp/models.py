from django.db import models

# Create your models here.
class LoginTable(models.Model):
    username=models.CharField(max_length=100,null=True,blank=True)
    password=models.CharField(max_length=100,null=True,blank=True)
    usertype=models.CharField(max_length=100,null=True,blank=True)
class UserTable(models.Model):
    name=models.CharField(max_length=100,null=True,blank=True)
    email_id=models.CharField(max_length=100,null=True,blank=True)
    phoneno=models.BigIntegerField(null=True,blank=True)
    address=models.CharField(max_length=100,null=True,blank=True)
    acdetails=models.CharField(max_length=100,null=True,blank=True)
    LOGINID=models.ForeignKey(LoginTable,on_delete=models.CASCADE,null=True,blank=True)
    image=models.FileField(null=True,blank=True)
class MerchantTable(models.Model):
    name=models.CharField(max_length=100,null=True,blank=True)
    email_id=models.CharField(max_length=100,null=True,blank=True)
    phoneno=models.BigIntegerField(null=True,blank=True)
    address=models.CharField(max_length=100,null=True,blank=True)
    acdetails=models.CharField(max_length=100,null=True,blank=True)
    LOGINID=models.ForeignKey(LoginTable,on_delete=models.CASCADE,null=True,blank=True)
    image=models.FileField(null=True,blank=True)
    id_proof=models.FileField(null=True,blank=True)

class StaffTable(models.Model):
    name=models.CharField(max_length=100,null=True,blank=True)
    email_id=models.CharField(max_length=100,null=True,blank=True)
    phoneno=models.BigIntegerField(null=True,blank=True)
    address=models.CharField(max_length=100,null=True,blank=True)
    LOGINID=models.ForeignKey(LoginTable,on_delete=models.CASCADE,null=True,blank=True)
    image=models.FileField(null=True,blank=True)

class ProductTable(models.Model):
    name=models.CharField(max_length=100,null=True,blank=True)
    category=models.CharField(max_length=100,null=True,blank=True)
    image=models.FileField(null=True,blank=True)
    price=models.IntegerField(null=True,blank=True)
    MERCHANTID=models.ForeignKey(MerchantTable,on_delete=models.CASCADE,null=True,blank=True)
    productdetails=models.TextField(null=True,blank=True)
    video=models.FileField(null=True,blank=True)
    # New fields for bidding end date
    bidding_end_date = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_sealed = models.BooleanField(default=False)
    extended_count = models.IntegerField(default=0)
    status = models.CharField(max_length=100, default='Pending')
    assigned_staff = models.ForeignKey(StaffTable, on_delete=models.SET_NULL, null=True, blank=True)
    rejection_reason = models.TextField(null=True, blank=True)
class ComplaintTable(models.Model):
    USERID=models.ForeignKey(UserTable,on_delete=models.CASCADE,null=True,blank=True)
    complaint=models.CharField(max_length=100,null=True,blank=True)
    reply=models.CharField(max_length=100,null=True,blank=True)
class MerchantComplaintTable(models.Model):
    MERCHANTID = models.ForeignKey(MerchantTable, on_delete=models.CASCADE, null=True, blank=True)
    complaint = models.CharField(max_length=100, null=True, blank=True)
    reply = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
class BiddingTable(models.Model):
    USERID=models.ForeignKey(UserTable,on_delete=models.CASCADE,null=True,blank=True)
    PRODUCTID=models.ForeignKey(ProductTable,on_delete=models.CASCADE,null=True,blank=True)
    price=models.IntegerField(null=True,blank=True)
    status=models.CharField(max_length=100,null=True,blank=True, default='Active')
    dateandtime=models.DateTimeField(null=True,blank=True)
    is_winner = models.BooleanField(default=False) 
class TransactionTable(models.Model):
    BIDDINGID=models.ForeignKey(BiddingTable,on_delete=models.CASCADE,null=True,blank=True)
    TransactionID=models.CharField(max_length=100,null=True,blank=True)
    dateandtime=models.DateTimeField(null=True,blank=True)
    amount = models.IntegerField(null=True,blank=True)
    payment_status = models.CharField(max_length=100,null=True,blank=True, default='Pending')
class AccountModel(models.Model):
    accountno = models.CharField(max_length=100, null=True, blank=True)
    IFSC_code = models.CharField(max_length=100, null=True, blank=True)
    bank_name = models.CharField(max_length=100, null=True, blank=True)
    USERID = models.ForeignKey(UserTable, on_delete=models.CASCADE, null=True, blank=True)