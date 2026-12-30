"use client";

import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { Requirement } from "@/types/api";

const propertyTypes = [
  ["apartment", "آپارتمان"],
  ["villa", "ویلا"],
  ["land", "زمین"],
  ["office", "اداری"],
  ["shop", "مغازه"],
  ["old_building", "کلنگی"],
  ["other", "سایر"],
];

const numberOrNull = (value: FormDataEntryValue | null) => {
  const text = String(value ?? "").trim();

  if (!text) return null;

  const number = Number(text);
  return Number.isFinite(number) ? number : null;
};

const splitList = (value: FormDataEntryValue | null) =>
  String(value ?? "")
    .split(/[،,]/)
    .map((item) => item.trim())
    .filter(Boolean);

export function RequirementCreateForm({
  clientId,
  requirement,
  onDone,
}: {
  clientId: string;
  requirement?: Requirement;
  onDone?: () => void;
}) {
  const [visible, setVisible] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const queryClient = useQueryClient();
  const isEditing = Boolean(requirement);

  const mutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api(
        isEditing
          ? `crm/requirements/${encodeURIComponent(requirement!.id)}`
          : `crm/clients/${encodeURIComponent(clientId)}/requirements`,
        {
          method: isEditing ? "PUT" : "POST",
          body: JSON.stringify(payload),
        }
      ),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: [
          `crm/clients/${encodeURIComponent(clientId)}/profile`,
        ],
      });

      setVisible(false);
      setErrorMessage("");
      onDone?.();
    },

    onError: (error: Error) => {
      setErrorMessage(error.message);
    },
  });

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage("");

    const form = new FormData(event.currentTarget);

    const listingType = String(form.get("listing_type"));

    const propertyTypeValues = form
      .getAll("property_types")
      .map(String);

    const payload: Record<string, unknown> = {
      listing_type: listingType,

      property_types: propertyTypeValues,

      currency: requirement?.currency || "IRT",

      min_price:
        listingType === "sale"
          ? numberOrNull(form.get("min_price"))
          : null,

      max_price:
        listingType === "sale"
          ? numberOrNull(form.get("max_price"))
          : null,

      min_deposit:
        listingType === "rent"
          ? numberOrNull(form.get("min_deposit"))
          : null,

      max_deposit:
        listingType === "rent"
          ? numberOrNull(form.get("max_deposit"))
          : null,

      min_monthly_rent:
        listingType === "rent"
          ? numberOrNull(form.get("min_monthly_rent"))
          : null,

      max_monthly_rent:
        listingType === "rent"
          ? numberOrNull(form.get("max_monthly_rent"))
          : null,

      min_area_sqm: numberOrNull(form.get("min_area_sqm")),
      max_area_sqm: numberOrNull(form.get("max_area_sqm")),

      min_bedrooms: numberOrNull(form.get("min_bedrooms")),

      cities: splitList(form.get("cities")),
      districts: splitList(form.get("districts")),
      must_have_features: splitList(form.get("features")),

      notes: String(form.get("notes") || "").trim() || null,
    };

    // center and radius_m are intentionally omitted.
    // Existing geographic settings must remain unchanged during editing.

    mutation.mutate(payload);
  }

  if (!visible && isEditing) {
    return (
      <Button
        type="button"
        size="sm"
        variant="outline"
        onClick={() => {
          setErrorMessage("");
          setVisible(true);
        }}
      >
        ویرایش نیازمندی
      </Button>
    );
  }

  return (
    <section
      className={
        isEditing
          ? "rounded-lg border p-4"
          : "rounded-xl border border-dashed border-teal-300 p-4"
      }
    >
      {!visible ? (
        <Button
          type="button"
          onClick={() => setVisible(true)}
        >
          + ثبت نیاز ملکی جدید
        </Button>
      ) : (
        <form onSubmit={submit} className="space-y-5">
          <div>
            <h3 className="font-bold text-slate-900">
              {isEditing
                ? "ویرایش نیاز ملکی مشتری"
                : "ثبت نیاز ملکی مشتری"}
            </h3>

            <p className="mt-1 text-sm text-muted-foreground">
              مشخصات ملک موردنظر مشتری را وارد کنید.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <label className="space-y-2 text-sm">
              نوع درخواست *

              <select
                name="listing_type"
                required
                defaultValue={requirement?.listing_type || "sale"}
                className="h-10 w-full rounded-md border border-input bg-card px-3"
              >
                <option value="sale">خرید</option>
                <option value="rent">اجاره</option>
              </select>
            </label>

            <div className="space-y-2 text-sm">
              نوع ملک

              <div className="flex flex-wrap gap-3">
                {propertyTypes.map(([value, label]) => (
                  <label
                    key={value}
                    className="flex items-center gap-1.5"
                  >
                    <input
                      type="checkbox"
                      name="property_types"
                      value={value}
                      defaultChecked={
                        requirement?.property_types.includes(value) ?? false
                      }
                    />

                    {label}
                  </label>
                ))}
              </div>
            </div>

            <Input
              name="min_price"
              type="number"
              min="0"
              step="any"
              defaultValue={requirement?.min_price ?? ""}
              placeholder="حداقل قیمت خرید (تومان)"
            />

            <Input
              name="max_price"
              type="number"
              min="0"
              step="any"
              defaultValue={requirement?.max_price ?? ""}
              placeholder="حداکثر قیمت خرید (تومان)"
            />

            <Input
              name="min_deposit"
              type="number"
              min="0"
              step="any"
              defaultValue={requirement?.min_deposit ?? ""}
              placeholder="حداقل ودیعه (تومان)"
            />

            <Input
              name="max_deposit"
              type="number"
              min="0"
              step="any"
              defaultValue={requirement?.max_deposit ?? ""}
              placeholder="حداکثر ودیعه (تومان)"
            />

            <Input
              name="min_monthly_rent"
              type="number"
              min="0"
              step="any"
              defaultValue={requirement?.min_monthly_rent ?? ""}
              placeholder="حداقل اجاره ماهانه (تومان)"
            />

            <Input
              name="max_monthly_rent"
              type="number"
              min="0"
              step="any"
              defaultValue={requirement?.max_monthly_rent ?? ""}
              placeholder="حداکثر اجاره ماهانه (تومان)"
            />

            <Input
              name="min_area_sqm"
              type="number"
              min="0.01"
              step="0.01"
              defaultValue={requirement?.min_area_sqm ?? ""}
              placeholder="حداقل متراژ (متر)"
            />

            <Input
              name="max_area_sqm"
              type="number"
              min="0.01"
              step="0.01"
              defaultValue={requirement?.max_area_sqm ?? ""}
              placeholder="حداکثر متراژ (متر)"
            />

            <Input
              name="min_bedrooms"
              type="number"
              min="0"
              step="1"
              defaultValue={requirement?.min_bedrooms ?? ""}
              placeholder="حداقل تعداد اتاق خواب"
            />

            <Input
              name="cities"
              defaultValue={requirement?.cities.join("، ") ?? ""}
              placeholder="شهرها؛ مثال: تهران، کرج"
            />

            <Input
              name="districts"
              defaultValue={requirement?.districts.join("، ") ?? ""}
              placeholder="محله‌ها؛ مثال: سعادت‌آباد، پونک"
            />

            <Input
              name="features"
              defaultValue={
                requirement?.must_have_features.join("، ") ?? ""
              }
              placeholder="امکانات؛ مثال: پارکینگ، آسانسور"
            />
          </div>

          <textarea
            name="notes"
            rows={3}
            defaultValue={requirement?.notes ?? ""}
            placeholder="توضیحات تکمیلی..."
            className="w-full rounded-md border border-input bg-card p-3 text-sm"
          />

          {errorMessage && (
            <p
              role="alert"
              className="rounded-lg bg-red-50 p-3 text-sm text-red-700"
            >
              خطا در ذخیره نیازمندی: {errorMessage}
            </p>
          )}

          <div className="flex gap-2">
            <Button
              type="submit"
              disabled={mutation.isPending}
            >
              {mutation.isPending
                ? "در حال ذخیره..."
                : isEditing
                  ? "ذخیره تغییرات"
                  : "ذخیره نیازمندی"}
            </Button>

            <Button
              type="button"
              variant="outline"
              disabled={mutation.isPending}
              onClick={() => {
                setVisible(false);
                setErrorMessage("");
              }}
            >
              انصراف
            </Button>
          </div>
        </form>
      )}
    </section>
  );
}