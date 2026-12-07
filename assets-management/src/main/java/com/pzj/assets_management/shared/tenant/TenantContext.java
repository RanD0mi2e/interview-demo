package com.pzj.assets_management.shared.tenant;

import java.util.Arrays;
import java.util.OptionalLong;
import java.util.stream.Collectors;

/**
 * 当前请求可访问的租户（子公司）。
 * <p>普通请求只有一个租户；集团视图（只读）可以有多个。写操作要求恰好一个租户。
 * 由 Web 拦截器在请求进入时设置，结束时必须 {@link #clear()}。
 */
public final class TenantContext {

    private static final ThreadLocal<long[]> TENANTS = new ThreadLocal<>();

    private TenantContext() {
    }

    public static void set(long... tenantIds) {
        TENANTS.set(tenantIds.clone());
    }

    public static void clear() {
        TENANTS.remove();
    }

    /** 恰好一个租户时返回它，否则返回空（没有上下文或处于集团视图）。 */
    public static OptionalLong singleTenantId() {
        long[] ids = TENANTS.get();
        return ids != null && ids.length == 1 ? OptionalLong.of(ids[0]) : OptionalLong.empty();
    }

    /** 转成 PG 数组字面量，如 "{1}"、"{1,2}"；没有上下文时返回空串（PG 侧会报错，查不到数据）。 */
    public static String asPgArray() {
        long[] ids = TENANTS.get();
        if (ids == null || ids.length == 0) {
            return "";
        }
        return Arrays.stream(ids).mapToObj(Long::toString).collect(Collectors.joining(",", "{", "}"));
    }
}
