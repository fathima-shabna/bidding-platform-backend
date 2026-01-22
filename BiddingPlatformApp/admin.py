from django.contrib import admin

from .models import *

# Register your models here.

admin.site.register(LoginTable)
admin.site.register(UserTable)
admin.site.register(MerchantTable)
admin.site.register(ProductTable)
admin.site.register(ComplaintTable)
admin.site.register(BiddingTable)
admin.site.register(TransactionTable)
admin.site.register(AccountModel)