from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q, Sum
from django.http import Http404
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, FormView, ListView, TemplateView, UpdateView

from apps.ai.models import AICreditBalance
from apps.billing.models import Subscription
from apps.channels.models import ChannelConnection
from apps.feedback.models import Feedback
from apps.products.models import Product
from apps.tenants.models import Membership, Tenant
from .forms import (
    FeedbackForm,
    PhoenixAuthenticationForm,
    ProductForm,
    SignupForm,
)


class PhoenixLoginView(LoginView):
    template_name = "dashboard/login.html"
    redirect_authenticated_user = True
    authentication_form = PhoenixAuthenticationForm


class SignupView(FormView):
    form_class = SignupForm
    template_name = "dashboard/signup.html"
    success_url = reverse_lazy("dashboard:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return self.redirect_to_dashboard()
        return super().dispatch(request, *args, **kwargs)

    def redirect_to_dashboard(self):
        from django.shortcuts import redirect

        return redirect("dashboard:home")

    @transaction.atomic
    def form_valid(self, form):
        user = form.save()
        tenant = Tenant.objects.create(
            name=form.cleaned_data["shop_name"],
            owner=user,
        )
        Membership.objects.create(
            tenant=tenant,
            user=user,
            role=Membership.Role.OWNER,
        )
        login(self.request, user)
        messages.success(self.request, "Welcome to Phoenix — your workspace is ready.")
        return super().form_valid(form)


class TenantContextMixin(LoginRequiredMixin):
    active_section = "home"

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            self.membership = None
            self.current_tenant = None
            return super().dispatch(request, *args, **kwargs)
        self.membership = (
            Membership.objects.select_related("tenant")
            .filter(
                user=request.user,
                is_active=True,
                tenant__is_active=True,
            )
            .order_by("tenant__name")
            .first()
        )
        self.current_tenant = self.membership.tenant if self.membership else None
        self.check_tenant_access()
        return super().dispatch(request, *args, **kwargs)

    def check_tenant_access(self):
        return None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "active_section": self.active_section,
                "current_tenant": self.current_tenant,
                "current_membership": self.membership,
            }
        )
        return context


class TenantManagerRequiredMixin(TenantContextMixin):
    allowed_roles = {
        Membership.Role.OWNER,
        Membership.Role.ADMIN,
        Membership.Role.MANAGER,
        Membership.Role.STAFF,
    }

    def check_tenant_access(self):
        if not self.membership or self.membership.role not in self.allowed_roles:
            raise PermissionDenied


class DashboardView(TenantContextMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if not self.current_tenant:
            context["workspace_missing"] = True
            return context

        products = Product.objects.filter(tenant=self.current_tenant)
        ai_balance = AICreditBalance.objects.filter(
            tenant=self.current_tenant
        ).first()
        subscription = Subscription.objects.filter(
            tenant=self.current_tenant
        ).first()
        context.update(
            {
                "product_count": products.count(),
                "active_product_count": products.filter(
                    status=Product.Status.ACTIVE
                ).count(),
                "draft_product_count": products.filter(
                    status=Product.Status.DRAFT
                ).count(),
                "inventory_total": products.aggregate(total=Sum("quantity"))[
                    "total"
                ]
                or 0,
                "connected_channel_count": ChannelConnection.objects.filter(
                    tenant=self.current_tenant,
                    status=ChannelConnection.Status.CONNECTED,
                ).count(),
                "recent_products": products.select_related("created_by")[:5],
                "ai_remaining": (
                    ai_balance.remaining_credits
                    if ai_balance
                    else settings.AI_DEFAULT_MONTHLY_CREDITS
                ),
                "ai_limit": (
                    ai_balance.monthly_limit
                    if ai_balance
                    else settings.AI_DEFAULT_MONTHLY_CREDITS
                ),
                "subscription": subscription,
            }
        )
        return context


class ProductListPage(TenantContextMixin, ListView):
    template_name = "dashboard/products/list.html"
    context_object_name = "products"
    paginate_by = 12
    active_section = "products"

    def get_queryset(self):
        if not self.current_tenant:
            return Product.objects.none()
        queryset = Product.objects.filter(tenant=self.current_tenant)
        search = self.request.GET.get("q", "").strip()
        status_value = self.request.GET.get("status", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(sku__icontains=search)
                | Q(category__icontains=search)
            )
        if status_value in Product.Status.values:
            queryset = queryset.filter(status=status_value)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.request.GET.get("q", "")
        context["status_filter"] = self.request.GET.get("status", "")
        context["status_choices"] = Product.Status.choices
        return context


class ProductCreatePage(TenantManagerRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "dashboard/products/form.html"
    active_section = "products"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.current_tenant
        return kwargs

    def form_valid(self, form):
        form.instance.tenant = self.current_tenant
        form.instance.created_by = self.request.user
        messages.success(self.request, "Product created successfully.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("dashboard:product-edit", kwargs={"uuid": self.object.uuid})


class ProductUpdatePage(TenantManagerRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "dashboard/products/form.html"
    slug_field = "uuid"
    slug_url_kwarg = "uuid"
    active_section = "products"

    def get_queryset(self):
        if not self.current_tenant:
            raise Http404
        return Product.objects.filter(tenant=self.current_tenant)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.current_tenant
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Product changes saved.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("dashboard:product-edit", kwargs={"uuid": self.object.uuid})


class ChannelsPage(TenantContextMixin, ListView):
    template_name = "dashboard/channels.html"
    context_object_name = "connections"
    active_section = "channels"

    def get_queryset(self):
        if not self.current_tenant:
            return ChannelConnection.objects.none()
        return ChannelConnection.objects.filter(tenant=self.current_tenant)


class AnalyticsPage(TenantContextMixin, TemplateView):
    template_name = "dashboard/analytics.html"
    active_section = "analytics"


class FeedbackPage(TenantContextMixin, CreateView):
    model = Feedback
    form_class = FeedbackForm
    template_name = "dashboard/feedback.html"
    success_url = reverse_lazy("dashboard:feedback")
    active_section = "feedback"

    def form_valid(self, form):
        if not self.current_tenant:
            raise PermissionDenied
        form.instance.tenant = self.current_tenant
        form.instance.user = self.request.user
        messages.success(self.request, "Thanks — your feedback was received.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["recent_feedback"] = (
            Feedback.objects.filter(
                tenant=self.current_tenant,
                user=self.request.user,
            )[:4]
            if self.current_tenant
            else Feedback.objects.none()
        )
        return context
