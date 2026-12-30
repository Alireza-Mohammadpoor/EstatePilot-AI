
"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { PageHeader } from "@/components/shared/page-header";
import { ErrorState, LoadingState } from "@/components/shared/states";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { RequirementCreateForm } from "@/components/crm/requirement-create-form";
import { useApiQuery } from "@/hooks/use-api-query";
import { api, ApiError } from "@/lib/api/client";
import { enumLabel } from "@/lib/i18n";
import { formatDate, formatMoney, formatNumber } from "@/lib/utils/format";
import type {
  ClientProfile as Profile,
  Requirement,
  RequirementMatch,
} from "@/types/api";

type PropertyData = Record<string, unknown>;

function StatCard({
  label,
  value,
  description,
}: {
  label: string;
  value: number;
  description: string;
}) {
  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-sm text-muted-foreground">{label}</p>
        <p className="mt-2 text-3xl font-bold tabular-nums">
          {formatNumber(value)}
        </p>
        <p className="mt-1 text-xs text-muted-foreground">{description}</p>
      </CardContent>
    </Card>
  );
}

function Section({
  title,
  count,
  children,
}: {
  title: string;
  count: number;
  children: React.ReactNode;
}) {
  return (
    <Card className="min-w-0">
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base">{title}</CardTitle>
        <span className="rounded-full bg-muted px-2.5 py-1 text-xs font-medium">
          {formatNumber(count)}
        </span>
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}

function EmptyMessage({
  children = "هنوز موردی ثبت نشده است.",
}: {
  children?: React.ReactNode;
}) {
  return (
    <p className="rounded-lg border border-dashed p-5 text-center text-sm text-muted-foreground">
      {children}
    </p>
  );
}

function propertyValue(
  property: PropertyData,
  keys: string[],
): string {
  for (const key of keys) {
    const value = property[key];

    if (typeof value === "string" || typeof value === "number") {
      if (String(value).trim()) return String(value);
    }
  }

  return "";
}

function propertyBoolean(
  property: PropertyData,
  key: string,
): boolean {
  return property[key] === true;
}

function propertyNumber(
  property: PropertyData,
  key: string,
): number | null {
  const value = property[key];

  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string" && value.trim()) {
    const parsed = Number(value);

    if (Number.isFinite(parsed)) return parsed;
  }

  return null;
}

function propertyTypeLabel(value: string): string {
  const labels: Record<string, string> = {
    apartment: "آپارتمان",
    villa: "ویلا",
    land: "زمین",
    office: "دفتر کار",
    shop: "مغازه",
    old_building: "کلنگی",
    other: "سایر",
  };

  return labels[value] ?? value;
}

function featureLabel(value: string): string {
  const normalized = value.trim().toLowerCase();

  const labels: Record<string, string> = {
    parking: "پارکینگ",
    elevator: "آسانسور",
    storage: "انباری",
    balcony: "بالکن",
    pool: "استخر",
    central_heating: "سیستم گرمایش مرکزی",
    gym: "باشگاه",
    yard: "حیاط",
    security: "نگهبانی",
    furnished: "مبله",
  };

  return labels[normalized] ?? value;
}

function matchReasonLabel(reason: string): string {
  const simpleLabels: Record<string, string> = {
    city: "شهر مطابق با درخواست مشتری",
    district: "محله مطابق با درخواست مشتری",
    under_budget: "قیمت پایین‌تر از سقف بودجه خرید",
    monthly_rent_under_budget: "اجاره ماهانه مناسب‌تر از سقف بودجه",
    deposit_under_budget: "ودیعه مناسب‌تر از سقف بودجه",
  };

  if (simpleLabels[reason]) return simpleLabels[reason];

  if (reason.startsWith("features:")) {
    const features = reason
      .slice("features:".length)
      .split(",")
      .filter(Boolean)
      .map(featureLabel);

    return features.length
      ? `امکانات مطابق: ${features.join("، ")}`
      : "امکانات موردنظر مشتری";
  }

  return reason;
}

function apiErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 409) {
      return "این نیازمندی غیرفعال است. برای دریافت پیشنهاد، ابتدا آن را فعال کنید.";
    }

    if (error.status === 403) {
      return "اجازه دسترسی به این عملیات را ندارید.";
    }

    if (error.status === 404) {
      return "اطلاعات موردنظر پیدا نشد.";
    }
  }

  return error instanceof Error
    ? error.message
    : "خطایی رخ داد. لطفاً دوباره تلاش کنید.";
}

function PropertyPrice({ property }: { property: PropertyData }) {
  const listingType = propertyValue(property, ["listing_type"]);
  const currency = propertyValue(property, ["currency"]) || "IRT";

  if (listingType === "sale") {
    const salePrice = propertyNumber(property, "sale_price");

    if (salePrice === null) {
      return (
        <p className="text-sm text-muted-foreground">
          قیمت فروش ثبت نشده است
        </p>
      );
    }

    return (
      <p className="text-sm font-medium">
        قیمت فروش: {formatMoney(salePrice, currency)}
      </p>
    );
  }

  const deposit = propertyNumber(property, "deposit_amount");
  const monthlyRent = propertyNumber(property, "monthly_rent");

  if (deposit === null && monthlyRent === null) {
    return (
      <p className="text-sm text-muted-foreground">
        اطلاعات رهن و اجاره ثبت نشده است
      </p>
    );
  }

  return (
    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm">
      {deposit !== null && (
        <span>
          ودیعه: {formatMoney(deposit, currency)}
        </span>
      )}
      {monthlyRent !== null && (
        <span>
          اجاره ماهانه: {formatMoney(monthlyRent, currency)}
        </span>
      )}
    </div>
  );
}

function PropertyMatchCard({
  match,
  index,
}: {
  match: RequirementMatch;
  index: number;
}) {
  const property = match.property as PropertyData;

  const title =
    propertyValue(property, ["title", "name", "headline"]) ||
    `ملک پیشنهادی ${index + 1}`;

  const city = propertyValue(property, ["city"]);
  const district = propertyValue(property, ["district", "neighborhood"]);
  const area = propertyNumber(property, "area_sqm");
  const bedrooms = propertyNumber(property, "bedrooms");
  const bathrooms = propertyNumber(property, "bathrooms");
  const propertyType = propertyValue(property, ["property_type"]);

  const amenities = [
    (propertyNumber(property, "parking_spaces") ?? 0) > 0
      ? "پارکینگ"
      : null,
    propertyBoolean(property, "has_elevator")
      ? "آسانسور"
      : null,
    propertyBoolean(property, "has_storage")
      ? "انباری"
      : null,
  ].filter(Boolean);

  const customFeatures = Array.isArray(match.amenities)
    ? match.amenities.filter(
        (feature): feature is string => typeof feature === "string",
      )
    : [];

  const location = [
    city,
    district,
    area !== null ? `${formatNumber(area)} متر مربع` : "",
  ].filter(Boolean);

  return (
    <article className="rounded-lg border bg-card p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-semibold">{title}</p>
          {propertyType && (
            <p className="mt-1 text-xs text-muted-foreground">
              {propertyTypeLabel(propertyType)}
            </p>
          )}
        </div>

        <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">
          تطبیق {formatNumber(match.score)}٪
        </span>
      </div>

      <p className="mt-3 text-xs text-muted-foreground">
        {location.length
          ? location.join(" · ")
          : "جزئیات مکانی ثبت نشده"}
      </p>

      {(bedrooms !== null || bathrooms !== null) && (
        <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted-foreground">
          {bedrooms !== null && (
            <span>{formatNumber(bedrooms)} خواب</span>
          )}
          {bathrooms !== null && (
            <span>{formatNumber(bathrooms)} سرویس</span>
          )}
        </div>
      )}

      <PropertyPrice property={property} />

      {(amenities.length > 0 || customFeatures.length > 0) && (
        <div className="mt-3 flex flex-wrap gap-2">
          {[...amenities, ...customFeatures].map((feature, featureIndex) => (
            <span
              key={`${feature}-${featureIndex}`}
              className="rounded-full bg-muted px-2.5 py-1 text-xs"
            >
              {featureLabel(feature ?? "")}
            </span>
          ))}
        </div>
      )}

      {match.reasons.length > 0 && (
        <div className="mt-3 border-t pt-3">
          <p className="mb-2 text-xs font-semibold">
            دلایل تطبیق
          </p>
          <ul className="space-y-1 text-xs text-muted-foreground">
            {match.reasons.map((reason, reasonIndex) => (
              <li key={`${reason}-${reasonIndex}`}>
                <span className="ml-1 text-emerald-600">✓</span>
                {matchReasonLabel(reason)}
              </li>
            ))}
          </ul>
        </div>
      )}
    </article>
  );
}

function RequirementCard({
  requirement,
  clientId,
}: {
  requirement: Requirement;
  clientId: string;
}) {
  const [showMatches, setShowMatches] = useState(false);
  const queryClient = useQueryClient();

  const matchesMutation = useMutation({
    mutationFn: () =>
      api<RequirementMatch[]>(
        `crm/requirements/${encodeURIComponent(requirement.id)}/matches?limit=10`,
      ),
  });

  const activeMutation = useMutation({
    mutationFn: (isActive: boolean) =>
      api<Requirement>(
        `crm/requirements/${encodeURIComponent(requirement.id)}/active`,
        {
          method: "PATCH",
          body: JSON.stringify({ is_active: isActive }),
        },
      ),
    onSuccess: async () => {
      setShowMatches(false);
      matchesMutation.reset();

      await queryClient.invalidateQueries({
        queryKey: [
          `crm/clients/${encodeURIComponent(clientId)}/profile`,
        ],
      });
    },
  });

  const budget =
    requirement.listing_type === "sale"
      ? requirement.max_price
      : requirement.max_monthly_rent;

  return (
    <article className="rounded-lg border p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold">
            {enumLabel(requirement.listing_type)}
          </span>

          <span
            className={
              requirement.is_active
                ? "rounded-full bg-emerald-500/10 px-2.5 py-1 text-xs text-emerald-700 dark:text-emerald-400"
                : "rounded-full bg-muted px-2.5 py-1 text-xs text-muted-foreground"
            }
          >
            {requirement.is_active ? "فعال" : "غیرفعال"}
          </span>
        </div>

        <span className="text-xs text-muted-foreground">
          {requirement.currency === "IRT" ? "تومان" : "ریال"}
        </span>
      </div>

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <div>
          <p className="text-xs text-muted-foreground">سقف بودجه</p>
          <p className="mt-1 text-sm font-medium">
            {formatMoney(budget, requirement.currency)}
          </p>
        </div>

        <div>
          <p className="text-xs text-muted-foreground">
            شهرها و محله‌ها
          </p>
          <p className="mt-1 text-sm font-medium">
            {[...requirement.cities, ...requirement.districts].join("، ") ||
              "مشخص نشده"}
          </p>
        </div>

        <div>
          <p className="text-xs text-muted-foreground">نوع ملک</p>
          <p className="mt-1 text-sm font-medium">
            {requirement.property_types.length
              ? requirement.property_types.map(enumLabel).join("، ")
              : "محدودیتی ثبت نشده"}
          </p>
        </div>

        <div>
          <p className="text-xs text-muted-foreground">
            امکانات درخواستی
          </p>
          <p className="mt-1 text-sm font-medium">
            {requirement.must_have_features.length
              ? requirement.must_have_features.map(featureLabel).join("، ")
              : "مشخص نشده"}
          </p>
        </div>
      </div>

      <div className="mt-3 grid gap-3 rounded-lg bg-muted/40 p-3 sm:grid-cols-2">
        <div>
          <p className="text-xs text-muted-foreground">محدوده متراژ</p>
          <p className="mt-1 text-sm font-medium">
            {requirement.min_area_sqm !== null || requirement.max_area_sqm !== null
              ? `${requirement.min_area_sqm !== null ? formatNumber(Number(requirement.min_area_sqm)) : "بدون محدودیت"} تا ${requirement.max_area_sqm !== null ? formatNumber(Number(requirement.max_area_sqm)) : "بدون محدودیت"} متر`
              : "بدون تعیین"}
          </p>
        </div>

        <div>
          <p className="text-xs text-muted-foreground">حداقل اتاق خواب</p>
          <p className="mt-1 text-sm font-medium">
            {requirement.min_bedrooms !== null
              ? `${formatNumber(requirement.min_bedrooms)} اتاق`
              : "بدون تعیین"}
          </p>
        </div>

        {requirement.listing_type === "SALE" && (
          <div>
            <p className="text-xs text-muted-foreground">محدوده قیمت خرید</p>
            <p className="mt-1 text-sm font-medium">
              {requirement.min_price !== null || requirement.max_price !== null
                ? `${requirement.min_price !== null ? formatMoney(requirement.min_price, requirement.currency) : "بدون محدودیت"} تا ${requirement.max_price !== null ? formatMoney(requirement.max_price, requirement.currency) : "بدون محدودیت"}`
                : "بدون تعیین"}
            </p>
          </div>
        )}

        {requirement.listing_type === "RENT" && (
          <>
            <div>
              <p className="text-xs text-muted-foreground">مبلغ ودیعه</p>
              <p className="mt-1 text-sm font-medium">
                {requirement.min_deposit !== null || requirement.max_deposit !== null
                  ? `${requirement.min_deposit !== null ? formatMoney(requirement.min_deposit, requirement.currency) : "بدون محدودیت"} تا ${requirement.max_deposit !== null ? formatMoney(requirement.max_deposit, requirement.currency) : "بدون محدودیت"}`
                  : "بدون تعیین"}
              </p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">اجاره ماهانه</p>
              <p className="mt-1 text-sm font-medium">
                {requirement.min_monthly_rent !== null || requirement.max_monthly_rent !== null
                  ? `${requirement.min_monthly_rent !== null ? formatMoney(requirement.min_monthly_rent, requirement.currency) : "بدون محدودیت"} تا ${requirement.max_monthly_rent !== null ? formatMoney(requirement.max_monthly_rent, requirement.currency) : "بدون محدودیت"}`
                  : "بدون تعیین"}
              </p>
            </div>
          </>
        )}
      </div>

      {requirement.notes && (
        <p className="mt-3 whitespace-pre-wrap text-sm text-muted-foreground">
          {requirement.notes}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-2">
        <RequirementCreateForm
          clientId={clientId}
          requirement={requirement}
        />

        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={activeMutation.isPending}
          onClick={() =>
            activeMutation.mutate(!requirement.is_active)
          }
        >
          {activeMutation.isPending
            ? "در حال ذخیره..."
            : requirement.is_active
              ? "غیرفعال‌کردن"
              : "فعال‌کردن"}
        </Button>

        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={!requirement.is_active || matchesMutation.isPending}
          onClick={() => {
            if (showMatches) {
              setShowMatches(false);
              return;
            }

            setShowMatches(true);
            matchesMutation.mutate();
          }}
        >
          {matchesMutation.isPending
            ? "در حال جست‌وجو..."
            : showMatches
              ? "بستن نتایج تطبیق"
              : "مشاهده املاک پیشنهادی"}
        </Button>
      </div>

      {activeMutation.error && (
        <p role="alert" className="mt-2 text-xs text-red-600">
          {apiErrorMessage(activeMutation.error)}
        </p>
      )}

      {showMatches && (
        <div className="mt-4 space-y-3 border-t pt-4">
          <h4 className="font-semibold">
            املاک مطابق نیاز مشتری
          </h4>

          {matchesMutation.isPending && (
            <p className="text-sm text-muted-foreground">
              در حال بررسی املاک موجود...
            </p>
          )}

          {matchesMutation.error && (
            <div
              role="alert"
              className="rounded-lg border border-red-500/20 bg-red-500/5 p-3 text-sm text-red-600"
            >
              {apiErrorMessage(matchesMutation.error)}

              <Button
                type="button"
                size="sm"
                variant="outline"
                className="mt-2"
                onClick={() => matchesMutation.mutate()}
              >
                تلاش مجدد
              </Button>
            </div>
          )}

          {matchesMutation.data?.length === 0 && (
            <EmptyMessage>
              ملکی با شرایط این مشتری در موجودی فعلی پیدا نشد.
            </EmptyMessage>
          )}

          {matchesMutation.data?.map((match, index) => (
            <PropertyMatchCard
              key={String(match.property.id ?? index)}
              match={match}
              index={index}
            />
          ))}
        </div>
      )}
    </article>
  );
}

export function ClientProfile({
  clientId,
}: {
  clientId: string;
}) {
  const { data, error, isPending, refetch } = useApiQuery<Profile>(
    `crm/clients/${encodeURIComponent(clientId)}/profile`,
  );

  if (isPending) return <LoadingState />;

  if (error) {
    return (
      <ErrorState
        error={error}
        onRetry={() => void refetch()}
      />
    );
  }

  const {
    client,
    requirements,
    leads,
    activities,
    open_tasks,
  } = data;

  return (
    <div dir="rtl" className="space-y-6">
      <PageHeader
        title={client.full_name}
        description="پرونده مشتری و تاریخچه ارتباطات"
      />

      <Card>
        <CardContent className="p-5">
          <div className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
            <div className="space-y-2">
              <h2 className="text-xl font-bold">
                {client.full_name}
              </h2>

              <div className="flex flex-wrap gap-2">
                {client.client_types.map((type) => (
                  <span
                    key={type}
                    className="rounded-full bg-primary/10 px-3 py-1 text-xs font-medium text-primary"
                  >
                    {enumLabel(type)}
                  </span>
                ))}
              </div>
            </div>

            <div className="grid gap-3 text-sm sm:grid-cols-2">
              <div className="rounded-lg bg-muted/50 p-3">
                <p className="text-xs text-muted-foreground">
                  شماره تماس
                </p>
                <p className="mt-1 font-semibold" dir="ltr">
                  {client.phone || "ثبت نشده"}
                </p>
              </div>

              <div className="rounded-lg bg-muted/50 p-3">
                <p className="text-xs text-muted-foreground">
                  تلگرام
                </p>
                <p className="mt-1 font-semibold" dir="ltr">
                  {client.telegram_username
                    ? `@${client.telegram_username.replace(/^@/, "")}`
                    : "متصل نیست"}
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="نیازمندی‌ها"
          value={requirements.length}
          description="درخواست‌های ثبت‌شده مشتری"
        />

        <StatCard
          label="سرنخ‌ها"
          value={leads.length}
          description="فرصت‌های فروش و اجاره"
        />

        <StatCard
          label="تعاملات"
          value={activities.length}
          description="سوابق ارتباط با مشتری"
        />

        <StatCard
          label="وظایف باز"
          value={open_tasks.length}
          description="پیگیری‌های باقی‌مانده"
        />
      </div>

      <RequirementCreateForm clientId={clientId} />

      <div className="grid gap-4 xl:grid-cols-2">
        <Section
          title="نیازمندی‌های مشتری"
          count={requirements.length}
        >
          {requirements.length === 0 ? (
            <EmptyMessage />
          ) : (
            <div className="space-y-3">
              {requirements.map((requirement) => (
                <RequirementCard
                  key={requirement.id}
                  requirement={requirement}
                  clientId={clientId}
                />
              ))}
            </div>
          )}
        </Section>

        <Section title="سرنخ‌ها و فرصت‌ها" count={leads.length}>
          {leads.length === 0 ? (
            <EmptyMessage />
          ) : (
            <div className="space-y-3">
              {leads.map((lead) => (
                <div
                  key={lead.id}
                  className="rounded-lg border p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold">
                      {enumLabel(lead.stage)}
                    </span>

                    <span className="rounded-full bg-muted px-3 py-1 text-xs">
                      {enumLabel(lead.source)}
                    </span>
                  </div>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-sm">
                    <div>
                      <p className="text-xs text-muted-foreground">
                        حداکثر بودجه
                      </p>
                      <p className="mt-1 font-medium">
                        {formatMoney(lead.budget_max, lead.currency)}
                      </p>
                    </div>

                    <div className="text-left">
                      <p className="text-xs text-muted-foreground">
                        امتیاز ارزیابی
                      </p>
                      <p className="mt-1 font-semibold">
                        {lead.qualification_score == null
                          ? "ارزیابی نشده"
                          : `${formatNumber(lead.qualification_score)} از ۱۰۰`}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Section>

        <Section
          title="تاریخچه تعاملات"
          count={activities.length}
        >
          {activities.length === 0 ? (
            <EmptyMessage />
          ) : (
            <div className="relative space-y-4 border-r pr-4">
              {activities.map((activity) => (
                <div key={activity.id} className="relative">
                  <span className="absolute -right-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-primary ring-4 ring-background" />

                  <p className="text-xs text-muted-foreground">
                    {formatDate(activity.occurred_at)}
                  </p>

                  <p className="mt-1 text-sm font-semibold">
                    {enumLabel(activity.type)}
                  </p>

                  {(activity.subject || activity.body) && (
                    <p className="mt-1 whitespace-pre-wrap text-sm text-muted-foreground">
                      {activity.subject || activity.body}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </Section>

        <Section
          title="وظایف و پیگیری‌های باز"
          count={open_tasks.length}
        >
          {open_tasks.length === 0 ? (
            <EmptyMessage />
          ) : (
            <div className="space-y-3">
              {open_tasks.map((task) => (
                <div
                  key={task.id}
                  className="flex items-start justify-between gap-3 rounded-lg border p-4"
                >
                  <div className="min-w-0">
                    <p className="font-medium">{task.title}</p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      مهلت انجام: {formatDate(task.due_at)}
                    </p>
                  </div>

                  <span className="shrink-0 rounded-full bg-amber-500/10 px-3 py-1 text-xs text-amber-700 dark:text-amber-400">
                    {enumLabel(task.status)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </Section>
      </div>
    </div>
  );
}
